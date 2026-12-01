/**
 * WebSocket lifecycle for `/ws/chat`.
 *
 * State machine:
 *   idle → connecting → open → generating → open
 *                       ↓         ↓
 *                    closed/error (reconnect only when idle & safe)
 *
 * Safety rules:
 *  - never re-send an in-flight message after reconnecting (no duplicates)
 *  - always clear the generating flag on close/error (no stuck UI)
 *  - bounded reconnect attempts (3) with increasing delay
 */

import { useChatStore } from '../stores/chatStore'
import type { ServerEvent } from '../types'
import { websocketUrl } from './api'

const MAX_RECONNECT_ATTEMPTS = 3

let socket: WebSocket | null = null
let manuallyClosed = false
let reconnectAttempts = 0
let reconnectTimer: ReturnType<typeof setTimeout> | null = null
let pendingMessageId: string | null = null

function store() {
  return useChatStore()
}

function clearReconnectTimer(): void {
  if (reconnectTimer !== null) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
}

/** Open (or reuse) the chat socket for a session. */
export function connect(sessionId: string): void {
  if (socket && (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING)) {
    return
  }
  clearReconnectTimer()
  manuallyClosed = false
  const chat = store()
  chat.connection = 'connecting'

  socket = new WebSocket(websocketUrl(sessionId))

  socket.onopen = () => {
    chat.connection = 'open'
    reconnectAttempts = 0
  }

  socket.onmessage = (event: MessageEvent<string>) => {
    handleServerEvent(event.data)
  }

  socket.onerror = () => {
    chat.connection = 'error'
  }

  socket.onclose = () => {
    socket = null
    const wasGenerating = chat.generating
    if (chat.connection !== 'error') {
      chat.connection = 'closed'
    }

    // Never leave the interface stuck in a generating state.
    if (wasGenerating) {
      chat.setGenerating(false)
      if (pendingMessageId) {
        chat.finishMessage(pendingMessageId, 'error')
        pendingMessageId = null
      }
      chat.setError('The connection was lost while generating a response.')
    }

    // Reconnect only when safe (idle) and necessary (not user-initiated).
    if (!manuallyClosed && !wasGenerating && reconnectAttempts < MAX_RECONNECT_ATTEMPTS) {
      reconnectAttempts += 1
      const delayMs = 500 * reconnectAttempts
      reconnectTimer = setTimeout(() => connect(sessionId), delayMs)
    }
  }
}

function handleServerEvent(raw: string): void {
  const chat = store()
  let payload: ServerEvent
  try {
    payload = JSON.parse(raw) as ServerEvent
  } catch {
    chat.setError('Received an invalid response from the server.')
    return
  }

  switch (payload.status) {
    case 'started':
      break
    case 'streaming':
      if (payload.token && pendingMessageId) {
        chat.appendToken(pendingMessageId, payload.token)
      }
      break
    case 'done':
      if (pendingMessageId) {
        chat.finishMessage(pendingMessageId, 'complete')
        pendingMessageId = null
      }
      chat.setGenerating(false)
      break
    case 'error': {
      const message = payload.message ?? 'An error occurred while generating your response.'
      if (pendingMessageId) {
        chat.finishMessage(pendingMessageId, 'error')
        pendingMessageId = null
      }
      chat.setGenerating(false)
      chat.setError(message)
      break
    }
    default:
      // Lenient fallback: accept a bare token event without a status field.
      if (payload.token && pendingMessageId) {
        chat.appendToken(pendingMessageId, payload.token)
      }
      break
  }
}

/**
 * Send one user question. Returns false (and surfaces an error) when the
 * socket is not open — the caller never sends twice for one question.
 */
export function sendChatMessage(text: string): boolean {
  const chat = store()
  if (!socket || socket.readyState !== WebSocket.OPEN) {
    chat.setError('Not connected to the server. Please wait for the connection.')
    return false
  }

  chat.clearError()
  chat.appendUserMessage(text)
  const pending = chat.appendPendingAssistant()
  pendingMessageId = pending.id
  chat.setGenerating(true)

  try {
    socket.send(JSON.stringify({ message: text }))
  } catch {
    chat.finishMessage(pending.id, 'error')
    pendingMessageId = null
    chat.setGenerating(false)
    chat.setError('The message could not be sent.')
    return false
  }
  return true
}

/** Close the socket without triggering reconnection. */
export function disconnect(): void {
  manuallyClosed = true
  clearReconnectTimer()
  if (socket) {
    socket.close()
    socket = null
  }
}

/** Current socket state (used by tests and diagnostics). */
export function socketState(): number {
  return socket ? socket.readyState : WebSocket.CLOSED
}

/** Reset module-level state — test helper, never used by the UI. */
export function resetSocketForTests(): void {
  disconnect()
  manuallyClosed = false
  reconnectAttempts = 0
  pendingMessageId = null
}
