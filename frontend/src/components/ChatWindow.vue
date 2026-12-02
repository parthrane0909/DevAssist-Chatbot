<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

import { useSession } from '../composables/useSession'
import { useChatStore } from '../stores/chatStore'
import { retryMessage } from '../services/chatSocket'
import ChatInput from './ChatInput.vue'
import MessageItem from './MessageItem.vue'

const chat = useChatStore()
const { initialize, initializing, initError } = useSession()
const scroller = ref<HTMLElement | null>(null)
const SUGGESTIONS = [
  'Explain binary search with a C++ example',
  'Help me debug this Python function',
  'Design a scalable URL shortener',
  'Explain time and space complexity',
]
const conversationTitle = computed(() => {
  const active = chat.sessions.find((x) => x.id === chat.sessionId)
  return active?.title && active.title !== 'New conversation' ? active.title : 'New conversation'
})

const connectionLabel = computed(() => {
  switch (chat.connection) {
    case 'open':
      // WebSocket connectivity only — says nothing about the LLM provider.
      return 'WS connected'
    case 'connecting':
      return 'WS connecting…'
    case 'error':
      return 'WS error'
    case 'closed':
      return 'WS disconnected'
    default:
      return 'WS offline'
  }
})

const providerLabel = computed(() => {
  if (!chat.backendConnected) return 'Backend offline'
  const name =
    chat.provider === 'groq' ? 'Groq' : chat.provider === 'mock' ? 'Mock' : chat.provider
  const init = chat.providerInitialized ? 'initialized' : 'not initialized'
  // Honest wording: initialized ≠ reachable; provider errors surface separately.
  return `${name} provider · ${init}`
})

const connectionTone = computed(() => {
  switch (chat.connection) {
    case 'open':
      return 'bg-[#5bf955]/12 text-[#5bf955]'
    case 'connecting':
      return 'bg-[#d6a348]/15 text-[#d6a348]'
    case 'error':
      return 'bg-[#da2408]/12 text-[#da2408]'
    default:
      return 'border border-[#29292c] bg-[#1c1c1e] text-[#a5a5a8]'
  }
})

// Auto-scroll whenever content grows (message added or token streamed).
watch(
  () => chat.messages.map((message) => message.content.length).join('|'),
  () => {
    void nextTick(() => {
      scroller.value?.scrollTo({ top: scroller.value.scrollHeight })
    })
  },
)
</script>

<template>
  <main class="flex min-h-0 flex-1 flex-col bg-[#151515]">
    <!-- Header -->
    <header
      class="flex flex-wrap items-center justify-between gap-3 border-b border-[#242427] bg-[#151515] px-7 py-3.5"
    >
      <div class="flex min-w-0 items-center gap-2">
        <button
          type="button"
          class="rounded-md p-1 text-[#a5a5a8] hover:bg-[#29292c] hover:text-white md:hidden"
          aria-label="Open menu"
          data-testid="mobile-menu"
          @click="chat.toggleSidebar()"
        >
          <svg
            width="17"
            height="17"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            aria-hidden="true"
          ><path d="M3 6h18M3 12h18M3 18h18" /></svg>
        </button>
        <h2 class="truncate text-[13px] font-semibold text-[#ededed]">
          {{ conversationTitle }}
        </h2>
        <p class="text-[11px] text-[#a5a5a8]">
          Programming-only assistant with document RAG
        </p>
      </div>
      <span
        class="flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium"
        :class="connectionTone"
        data-testid="connection-status"
      >
        <span
          class="h-1.5 w-1.5 rounded-full"
          :class="chat.connection === 'open' ? 'bg-[#5bf955]' : 'bg-current'"
          aria-hidden="true"
        />
        {{ connectionLabel }}
      </span>
      <!-- Provider observability: backend + selected provider + init (no secrets). -->
      <span
        class="flex items-center gap-2 rounded-full border border-[#29292c] bg-[#1c1c1e] px-3 py-1 text-xs font-medium text-[#a5a5a8]"
        data-testid="provider-status"
      >
        {{ providerLabel }}
      </span>
      <span
        v-if="chat.providerMock"
        class="rounded-full bg-[#d6a348]/15 px-3 py-1 text-xs font-medium text-[#d6a348]"
        data-testid="mock-indicator"
      >
        Mock mode
      </span>
    </header>

    <!-- Error banner -->
    <div
      v-if="chat.lastError"
      class="flex items-center justify-between gap-4 border-b border-[#da2408]/30 bg-[#da2408]/10 px-7 py-2.5 text-sm text-[#da2408]"
      role="alert"
      data-testid="error-banner"
    >
      <span>{{ chat.lastError }}</span>
      <button
        type="button"
        class="shrink-0 rounded px-2 py-0.5 text-[#da2408] hover:bg-[#da2408]/15"
        @click="chat.clearError()"
      >
        Dismiss
      </button>
    </div>

    <!-- Messages -->
    <div
      ref="scroller"
      class="min-h-0 flex-1 overflow-y-auto bg-[#151515] px-6 py-6"
      data-testid="message-list"
    >
      <div
        v-if="!chat.hasMessages"
        class="flex h-full flex-col items-center justify-center gap-3 text-center"
      >
        <div
          class="flex h-12 w-12 items-center justify-center rounded-xl bg-[#17301a] font-mono text-[#5bf955]"
          aria-hidden="true"
        >
          &lt;/&gt;
        </div>
        <p class="text-[18px] font-semibold text-[#f3f3f3]">
          What are we building today?
        </p>
        <p class="max-w-md text-[13px] leading-relaxed text-[#a5a5a8]">
          Ask about code, debug an issue, explore algorithms, or design a system.
        </p>
        <div class="mt-1 grid w-full max-w-2xl grid-cols-1 gap-2 sm:grid-cols-2">
          <button
            v-for="s in SUGGESTIONS"
            :key="s"
            type="button"
            class="rounded-xl border border-[#29292c] bg-[#1c1c1e] px-3 py-2.5 text-left text-[12.5px] text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
            @click="chat.prefill(s)"
          >
            {{ s }}
          </button>
        </div>
        <button
          v-if="!chat.sessionId && initError"
          type="button"
          class="mt-2 rounded-lg bg-[#5bf955] px-4 py-2 text-sm font-medium text-white hover:bg-[#46df42] disabled:opacity-60"
          :disabled="initializing"
          @click="initialize()"
        >
          {{ initializing ? 'Connecting…' : 'Retry connection' }}
        </button>
      </div>

      <div
        v-else
        class="mx-auto flex max-w-[1080px] flex-col gap-5"
      >
        <MessageItem
          v-for="message in chat.messages"
          :key="message.id"
          :message="message"
          :can-retry="!chat.generating"
          :retrying="chat.retryingId === message.id"
          @retry="retryMessage"
        />
        <!-- Sources: actual retrieved backend data only; not-grounded otherwise -->
        <div
          v-if="chat.grounded && chat.sources.length"
          class="rounded-xl border border-[#29292c] bg-[#1c1c1e] p-3"
          data-testid="sources-panel"
        >
          <p class="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#77777d]">
            Sources
          </p>
          <ul class="space-y-1.5">
            <li
              v-for="(src, i) in chat.sources"
              :key="i"
              class="rounded-lg border border-[#29292c] bg-[#151515] p-2"
            >
              <span class="truncate font-mono text-[11px] text-[#5bf955]">{{ src.filename }}</span>
              <span class="ml-1 text-[10px] text-[#77777d]">#{{ src.chunk_index }}</span>
              <p class="mt-1 line-clamp-2 text-[11px] leading-snug text-[#a5a5a8]">
                {{ src.excerpt }}
              </p>
            </li>
          </ul>
        </div>
      </div>
    </div>

    <!-- Composer -->
    <ChatInput />
  </main>
</template>
