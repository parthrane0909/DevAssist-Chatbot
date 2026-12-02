<script setup lang="ts">
import { ref } from 'vue'

import type { ChatMessage } from '../types'
import MarkdownContent from './MarkdownContent.vue'

defineProps<{ message: ChatMessage; canRetry?: boolean; retrying?: boolean }>()
defineEmits<{ retry: [messageId: string] }>()

const copied = ref(false)
async function copyMessage(content: string): Promise<void> {
  try {
    if (!navigator.clipboard?.writeText) throw new Error('no clipboard')
    await navigator.clipboard.writeText(content)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {
    copied.value = false
  }
}
</script>

<template>
  <!-- User: right-aligned compact dark graphite bubble -->
  <div
    v-if="message.role === 'user'"
    class="flex w-full justify-end"
    data-testid="message-user"
  >
    <div
      class="max-w-[70%] rounded-2xl bg-[#242427] px-3.5 py-2 text-sm text-[#f3f3f3]"
      data-testid="user-bubble"
    >
      <p class="whitespace-pre-wrap break-words">
        {{ message.content }}
      </p>
    </div>
  </div>

  <!-- Assistant: left, directly on graphite; no big coloured bubble -->
  <div
    v-else
    class="flex w-full justify-start"
    data-testid="message-assistant"
  >
    <div
      class="max-w-[1080px] flex-1 px-1 py-0.5"
      data-testid="assistant-bubble"
    >
      <MarkdownContent :content="message.content" />
      <span
        v-if="message.status === 'streaming'"
        class="ml-0.5 inline-block h-4 w-2 align-middle bg-[#5bf955]"
        aria-label="Generating"
        data-testid="streaming-cursor"
      />

      <!-- message actions: Copy + Retry (real; no fake share/like) -->
      <div
        v-if="message.status !== 'streaming'"
        class="mt-1.5 flex items-center gap-3"
      >
        <button
          type="button"
          class="rounded-md px-1.5 py-0.5 text-[11px] text-[#77777d] hover:bg-[#29292c] hover:text-white"
          data-testid="copy-message"
          @click="copyMessage(message.content)"
        >
          {{ copied ? 'Copied' : 'Copy' }}
        </button>
        <template v-if="message.status === 'error'">
          <button
            type="button"
            class="rounded-md border border-[#29292c] px-2 py-0.5 text-[11px] text-[#a5a5a8] hover:bg-[#29292c] hover:text-white disabled:opacity-50"
            data-testid="retry-button"
            :disabled="!canRetry || retrying"
            @click="$emit('retry', message.id)"
          >
            {{ retrying ? 'Retrying…' : 'Try again' }}
          </button>
          <span
            v-if="message.content === ''"
            class="text-[12px] text-[#da2408]"
            data-testid="message-error"
          >The response could not be generated.</span>
        </template>
      </div>
      <span
        v-if="retrying"
        class="mt-1 inline-block text-[11px] text-[#a5a5a8]"
        data-testid="retry-progress"
        aria-live="polite"
      >Retrying…</span>
    </div>
  </div>
</template>
