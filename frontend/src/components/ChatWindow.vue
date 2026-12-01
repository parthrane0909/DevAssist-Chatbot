<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'

import { useSession } from '../composables/useSession'
import { useChatStore } from '../stores/chatStore'
import ChatInput from './ChatInput.vue'
import MessageItem from './MessageItem.vue'

const chat = useChatStore()
const { initialize, initializing, initError } = useSession()
const scroller = ref<HTMLElement | null>(null)

const connectionLabel = computed(() => {
  switch (chat.connection) {
    case 'open':
      return 'Connected'
    case 'connecting':
      return 'Connecting…'
    case 'error':
      return 'Connection error'
    case 'closed':
      return 'Disconnected'
    default:
      return 'Offline'
  }
})

const connectionTone = computed(() => {
  switch (chat.connection) {
    case 'open':
      return 'bg-emerald-500/15 text-emerald-400'
    case 'connecting':
      return 'bg-amber-500/15 text-amber-400'
    case 'error':
      return 'bg-rose-500/15 text-rose-400'
    default:
      return 'bg-slate-700/60 text-slate-400'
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
  <main class="flex min-h-0 flex-col">
    <!-- Header -->
    <header
      class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 bg-slate-900/70 px-6 py-4"
    >
      <div>
        <h2 class="text-base font-semibold text-white">
          DevAssist Chatbot
        </h2>
        <p class="text-xs text-slate-400">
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
          :class="chat.connection === 'open' ? 'bg-emerald-400' : 'bg-current'"
          aria-hidden="true"
        />
        {{ connectionLabel }}
      </span>
    </header>

    <!-- Error banner -->
    <div
      v-if="chat.lastError"
      class="flex items-center justify-between gap-4 border-b border-rose-900/60 bg-rose-500/10 px-6 py-2.5 text-sm text-rose-300"
      role="alert"
      data-testid="error-banner"
    >
      <span>{{ chat.lastError }}</span>
      <button
        type="button"
        class="shrink-0 rounded px-2 py-0.5 text-rose-200 hover:bg-rose-500/20"
        @click="chat.clearError()"
      >
        Dismiss
      </button>
    </div>

    <!-- Messages -->
    <div
      ref="scroller"
      class="min-h-0 flex-1 overflow-y-auto px-6 py-6"
      data-testid="message-list"
    >
      <div
        v-if="!chat.hasMessages"
        class="flex h-full flex-col items-center justify-center gap-3 text-center"
      >
        <div
          class="flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-600/20 font-mono text-indigo-400"
          aria-hidden="true"
        >
          &lt;/&gt;
        </div>
        <p class="text-sm font-medium text-slate-300">
          Ask a programming question
        </p>
        <p class="max-w-sm text-xs leading-relaxed text-slate-500">
          Algorithms, debugging, system design, code review — or upload PDF, TXT and Markdown
          documents to get answers grounded in your own material.
        </p>
        <button
          v-if="!chat.sessionId && initError"
          type="button"
          class="mt-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500 disabled:opacity-60"
          :disabled="initializing"
          @click="initialize()"
        >
          {{ initializing ? 'Connecting…' : 'Retry connection' }}
        </button>
      </div>

      <div
        v-else
        class="mx-auto flex max-w-3xl flex-col gap-5"
      >
        <MessageItem
          v-for="message in chat.messages"
          :key="message.id"
          :message="message"
        />
      </div>
    </div>

    <!-- Composer -->
    <ChatInput />
  </main>
</template>
