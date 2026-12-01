<script setup lang="ts">
import type { ChatMessage } from '../types'
import MarkdownContent from './MarkdownContent.vue'

defineProps<{ message: ChatMessage }>()
</script>

<template>
  <div
    class="flex w-full"
    :class="message.role === 'user' ? 'justify-end' : 'justify-start'"
    :data-testid="`message-${message.role}`"
  >
    <div
      v-if="message.role === 'user'"
      class="max-w-[85%] rounded-2xl rounded-br-sm bg-indigo-600 px-4 py-2.5 text-sm text-white"
      data-testid="user-bubble"
    >
      <p class="whitespace-pre-wrap break-words">
        {{ message.content }}
      </p>
    </div>

    <div
      v-else
      class="max-w-[92%] rounded-2xl rounded-bl-sm border border-slate-700 bg-slate-800/70 px-4 py-3"
      data-testid="assistant-bubble"
    >
      <MarkdownContent :content="message.content" />
      <span
        v-if="message.status === 'streaming'"
        class="ml-0.5 inline-block h-4 w-2 align-middle bg-indigo-400"
        aria-label="Generating"
        data-testid="streaming-cursor"
      />
      <p
        v-if="message.status === 'error' && message.content === ''"
        class="text-sm text-rose-400"
        data-testid="message-error"
      >
        The response could not be generated.
      </p>
    </div>
  </div>
</template>
