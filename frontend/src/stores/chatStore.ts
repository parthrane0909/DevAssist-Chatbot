/**
 * Central chat state: session, messages, connection, uploads.
 *
 * Lives in Pinia so the sidebar, chat window and socket service all observe
 * the same single source of truth. State is in-memory only — a page refresh
 * starts a fresh session (documented behaviour).
 */

import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import type {
  ChatMessage,
  ConnectionStatus,
  UploadedDocument,
  UploadStatus,
} from '../types'

let messageCounter = 0

function nextMessageId(): string {
  messageCounter += 1
  return `msg-${messageCounter}`
}

export const useChatStore = defineStore('chat', () => {
  // --- session ----------------------------------------------------------
  const sessionId = ref<string | null>(null)

  // --- conversation -----------------------------------------------------
  const messages = ref<ChatMessage[]>([])
  const generating = ref(false)
  const connection = ref<ConnectionStatus>('idle')
  const lastError = ref<string | null>(null)

  // --- documents --------------------------------------------------------
  const documents = ref<UploadedDocument[]>([])
  const uploadStatuses = ref<UploadStatus[]>([])

  const hasMessages = computed(() => messages.value.length > 0)
  const documentCount = computed(() => documents.value.length)

  // --- session actions --------------------------------------------------
  function setSession(id: string): void {
    sessionId.value = id
  }

  // --- message actions --------------------------------------------------
  function appendUserMessage(content: string): ChatMessage {
    const message: ChatMessage = {
      id: nextMessageId(),
      role: 'user',
      content,
      status: 'complete',
      createdAt: Date.now(),
    }
    messages.value.push(message)
    return message
  }

  function appendPendingAssistant(): ChatMessage {
    const message: ChatMessage = {
      id: nextMessageId(),
      role: 'assistant',
      content: '',
      status: 'streaming',
      createdAt: Date.now(),
    }
    messages.value.push(message)
    return message
  }

  function appendToken(messageId: string, token: string): void {
    const message = messages.value.find((item) => item.id === messageId)
    if (message && message.status === 'streaming') {
      message.content += token
    }
  }

  function finishMessage(messageId: string, status: 'complete' | 'error'): void {
    const message = messages.value.find((item) => item.id === messageId)
    if (message) {
      message.status = status
    }
  }

  function setGenerating(value: boolean): void {
    generating.value = value
  }

  // --- error actions ----------------------------------------------------
  function setError(message: string): void {
    lastError.value = message
  }

  function clearError(): void {
    lastError.value = null
  }

  // --- upload actions ---------------------------------------------------
  function upsertUploadStatus(status: UploadStatus): void {
    const index = uploadStatuses.value.findIndex((item) => item.filename === status.filename)
    if (index === -1) {
      uploadStatuses.value.push(status)
    } else {
      uploadStatuses.value[index] = status
    }
  }

  function addDocument(document: UploadedDocument): void {
    documents.value.push(document)
  }

  function removeDocument(documentId: string): void {
    documents.value = documents.value.filter((item) => item.documentId !== documentId)
  }

  function clearUploadStatus(filename: string): void {
    uploadStatuses.value = uploadStatuses.value.filter((item) => item.filename !== filename)
  }

  return {
    // state
    sessionId,
    messages,
    generating,
    connection,
    lastError,
    documents,
    uploadStatuses,
    // getters
    hasMessages,
    documentCount,
    // actions
    setSession,
    appendUserMessage,
    appendPendingAssistant,
    appendToken,
    finishMessage,
    setGenerating,
    setError,
    clearError,
    upsertUploadStatus,
    addDocument,
    removeDocument,
    clearUploadStatus,
  }
})
