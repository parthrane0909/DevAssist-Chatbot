/** Session bootstrap: create a backend session and open the chat socket. */

import { ref } from 'vue'

import { connect } from '../services/chatSocket'
import { ApiError, createSession } from '../services/api'
import { useChatStore } from '../stores/chatStore'

export function useSession() {
  const chat = useChatStore()
  const initializing = ref(false)
  const initError = ref<string | null>(null)

  async function initialize(): Promise<void> {
    if (chat.sessionId || initializing.value) return
    initializing.value = true
    initError.value = null
    try {
      const { session_id } = await createSession()
      chat.setSession(session_id)
      connect(session_id)
    } catch (error) {
      initError.value =
        error instanceof ApiError ? error.message : 'Could not start a session.'
      chat.setError(initError.value)
    } finally {
      initializing.value = false
    }
  }

  return { initializing, initError, initialize }
}
