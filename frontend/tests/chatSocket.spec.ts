/** Unit tests: WebSocket connection state machine and event handling. */

import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  connect,
  disconnect,
  resetSocketForTests,
  sendChatMessage,
} from '../src/services/chatSocket'
import { useChatStore } from '../src/stores/chatStore'
import { FakeWebSocket, installFakeWebSocket } from './helpers/fakeWebSocket'

describe('chatSocket', () => {
  let chat: ReturnType<typeof useChatStore>

  beforeEach(() => {
    vi.useFakeTimers()
    installFakeWebSocket()
    setActivePinia(createPinia())
    chat = useChatStore()
    chat.setSession('session-1')
  })

  afterEach(() => {
    resetSocketForTests()
    vi.useRealTimers()
  })

  function openSocket(): FakeWebSocket {
    connect('session-1')
    const socket = FakeWebSocket.latest()
    socket.simulateOpen()
    return socket
  }

  it('opens a socket for the session and reports the open state', () => {
    connect('session-1')
    expect(chat.connection).toBe('connecting')
    const socket = FakeWebSocket.latest()
    expect(socket.url).toContain('/ws/chat?session_id=session-1')
    socket.simulateOpen()
    expect(chat.connection).toBe('open')
  })

  it('does not open a second socket while one is active', () => {
    connect('session-1')
    connect('session-1')
    expect(FakeWebSocket.instances).toHaveLength(1)
  })

  it('reports socket errors', () => {
    connect('session-1')
    const socket = FakeWebSocket.latest()
    socket.simulateOpen()
    socket.simulateError()
    expect(chat.connection).toBe('error')
  })

  it('refuses to send when the socket is not open', () => {
    const accepted = sendChatMessage('hello')
    expect(accepted).toBe(false)
    expect(chat.lastError).toContain('Not connected')
    expect(chat.messages).toHaveLength(0) // nothing half-sent
  })

  it('sends one message and streams tokens into a single bubble', () => {
    const socket = openSocket()
    expect(sendChatMessage('How do I sort a list?')).toBe(true)
    expect(socket.sent).toEqual([JSON.stringify({ message: 'How do I sort a list?' })])
    expect(chat.generating).toBe(true)
    expect(chat.messages).toHaveLength(2)
    expect(chat.messages[0]).toMatchObject({ role: 'user', content: 'How do I sort a list?' })
    expect(chat.messages[1]).toMatchObject({ role: 'assistant', content: '', status: 'streaming' })

    socket.simulateMessage({ status: 'started' })
    socket.simulateMessage({ token: 'Sorted ', status: 'streaming' })
    socket.simulateMessage({ token: 'arrays.', status: 'streaming' })
    expect(chat.messages[1].content).toBe('Sorted arrays.')

    socket.simulateMessage({ status: 'done' })
    expect(chat.generating).toBe(false)
    expect(chat.messages[1].status).toBe('complete')
  })

  it('surfaces server errors and clears the generating flag', () => {
    const socket = openSocket()
    sendChatMessage('hello')
    socket.simulateMessage({
      status: 'error',
      message: 'Traffic is high. Please wait 10 seconds before asking again.',
    })
    expect(chat.generating).toBe(false)
    expect(chat.lastError).toBe('Traffic is high. Please wait 10 seconds before asking again.')
    expect(chat.messages[1].status).toBe('error')
  })

  it('rejects malformed server payloads without crashing', () => {
    const socket = openSocket()
    socket.onmessage?.({ data: 'not-json' } as MessageEvent<string>)
    expect(chat.lastError).toContain('invalid response')
    expect(chat.generating).toBe(false)
  })

  it('never stays stuck in a generating state after an unexpected close', () => {
    const socket = openSocket()
    sendChatMessage('question')
    socket.simulateClose()
    expect(chat.generating).toBe(false)
    expect(chat.messages[1].status).toBe('error')
    expect(chat.lastError).toContain('connection was lost')
  })

  it('reconnects after an unexpected close while idle', () => {
    const socket = openSocket()
    socket.simulateClose()
    expect(chat.connection).toBe('closed')
    expect(FakeWebSocket.instances).toHaveLength(1)
    vi.advanceTimersByTime(500)
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('stops reconnecting after the maximum attempts', () => {
    openSocket().simulateClose() // → retry 1
    vi.advanceTimersByTime(500)
    FakeWebSocket.latest().simulateClose() // → retry 2
    vi.advanceTimersByTime(1000)
    FakeWebSocket.latest().simulateClose() // → retry 3
    vi.advanceTimersByTime(1500)
    FakeWebSocket.latest().simulateClose() // retry budget exhausted
    vi.advanceTimersByTime(10_000)
    expect(FakeWebSocket.instances).toHaveLength(4) // 1 original + MAX 3 retries
  })

  it('does not reconnect after a deliberate disconnect', () => {
    openSocket()
    disconnect()
    vi.advanceTimersByTime(5000)
    expect(FakeWebSocket.instances).toHaveLength(1)
    expect(chat.connection).not.toBe('open')
  })
})
