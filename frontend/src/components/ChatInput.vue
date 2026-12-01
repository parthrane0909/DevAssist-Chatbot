<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import { sendChatMessage } from '../services/chatSocket'
import { useChatStore } from '../stores/chatStore'

const chat = useChatStore()
const draft = ref('')
const textareaRef = ref<HTMLTextAreaElement | null>(null)

function submit(): void {
  const text = draft.value.trim()
  if (!text || chat.generating) return
  if (sendChatMessage(text)) {
    draft.value = ''
    void nextTick(() => textareaRef.value?.focus())
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    submit()
  }
}

// Keep the composer pinned to the bottom as the conversation grows.
watch(
  () => chat.messages.length,
  () => {
    void nextTick(() => textareaRef.value?.focus())
  },
)
</script>

<template>
  <div class="border-t border-slate-800 bg-slate-900/70 p-4">
    <div class="flex items-end gap-3 rounded-xl border border-slate-700 bg-slate-900 p-2 focus-within:border-indigo-500">
      <textarea
        ref="textareaRef"
        v-model="draft"
        rows="1"
        data-testid="chat-input"
        placeholder="Ask a programming question… (Enter to send, Shift+Enter for a new line)"
        class="max-h-40 min-h-[44px] flex-1 resize-none bg-transparent px-2 py-2 text-sm text-slate-100 placeholder-slate-500 focus:outline-none"
        :disabled="chat.generating"
        @keydown="onKeydown"
      />
      <button
        type="button"
        data-testid="send-button"
        class="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-slate-700 disabled:text-slate-400"
        :disabled="chat.generating || draft.trim().length === 0"
        @click="submit"
      >
        {{ chat.generating ? 'Generating…' : 'Send' }}
      </button>
    </div>
    <p class="mt-2 text-[11px] text-slate-500">
      DevAssist answers software-engineering questions only.
    </p>
  </div>
</template>
