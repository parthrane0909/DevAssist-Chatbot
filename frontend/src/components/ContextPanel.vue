<script setup lang="ts">
import { computed } from 'vue'

import { useChatStore } from '../stores/chatStore'

const chat = useChatStore()

const providerLabel = computed(() => {
  if (!chat.backendConnected) return 'Backend offline'
  return chat.provider === 'groq' ? 'Groq' : chat.provider === 'mock' ? 'Mock' : chat.provider
})

const recent = computed(() => chat.messages.slice(-6))
</script>

<template>
  <aside
    class="flex w-72 shrink-0 flex-col gap-4 overflow-y-auto border-l border-[#202023] bg-[#080909] p-4"
    aria-label="Context panel"
  >
    <header class="flex items-center justify-between">
      <h2 class="text-xs font-semibold uppercase tracking-wider text-[#a5a5a8]">
        Context
      </h2>
      <button
        type="button"
        class="rounded p-1 text-[#a5a5a8] hover:bg-[#e9d7f2] hover:text-[#f3f3f3]"
        aria-label="Collapse context panel"
        title="Collapse"
        @click="chat.toggleContext()"
      >
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><path d="M9 18l6-6-6-6" /></svg>
      </button>
    </header>

    <!-- Current conversation -->
    <section>
      <h3 class="mb-1.5 text-xs font-medium text-[#f3f3f3]">
        Current conversation
      </h3>
      <ul class="space-y-1 text-[11px] text-[#a5a5a8]">
        <li>Session: <span class="font-mono text-[#f3f3f3]">{{ chat.sessionId ? chat.sessionId.slice(0, 8) + '…' : '—' }}</span></li>
        <li>Messages: {{ chat.messages.length }}</li>
        <li>Generation: <span :class="chat.generating ? 'text-[#d6a348]' : 'text-[#f3f3f3]'">{{ chat.generating ? 'active' : 'idle' }}</span></li>
      </ul>
      <p
        v-if="recent.length === 0"
        class="mt-2 text-[11px] text-[#77777d]"
      >
        No messages yet.
      </p>
    </section>

    <!-- Knowledge context -->
    <section>
      <h3 class="mb-1.5 text-xs font-medium text-[#f3f3f3]">
        Knowledge context
      </h3>
      <p class="mb-1.5 text-[11px] text-[#77777d]">
        {{ chat.documentCount }} document(s) indexed
      </p>
      <ul class="space-y-1 text-[11px] text-[#a5a5a8]">
        <li
          v-for="doc in chat.documents"
          :key="doc.documentId"
          class="truncate"
        >
          {{ doc.filename }} · {{ doc.chunksProcessed }} chunks
        </li>
      </ul>
      <p
        v-if="chat.documentCount === 0"
        class="text-[11px] text-[#77777d]"
      >
        No documents uploaded.
      </p>
    </section>

    <!-- Retrieved sources for the latest response (real backend data only) -->
    <section data-testid="sources-panel">
      <h3 class="mb-1.5 text-xs font-medium text-[#f3f3f3]">
        Retrieved sources
      </h3>
      <p
        class="mb-1.5 text-[11px]"
        :class="chat.grounded ? 'text-[#5bf955]' : 'text-[#77777d]'"
      >
        {{ chat.grounded ? 'Answer grounded in uploaded documents' : 'Not document-grounded' }}
      </p>
      <ol class="space-y-2">
        <li
          v-for="(src, i) in chat.sources"
          :key="i"
          class="rounded-lg border border-[#29292c] bg-[#1c1c1e] p-2"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="truncate font-mono text-[11px] text-[#5bf955]">{{ src.filename }}</span>
            <span class="shrink-0 text-[10px] text-[#77777d]">#{{ src.chunk_index }}</span>
          </div>
          <p class="mt-1 line-clamp-3 text-[11px] leading-snug text-[#a5a5a8]">
            {{ src.excerpt }}
          </p>
          <p class="mt-1 text-[10px] text-[#77777d]">
            score {{ src.score.toFixed(3) }}
          </p>
        </li>
      </ol>
      <p
        v-if="chat.sources.length === 0"
        class="text-[11px] text-[#77777d]"
      >
        No sources retrieved for the latest response.
      </p>
    </section>

    <!-- AI configuration (safe; no secrets) -->
    <section>
      <h3 class="mb-1.5 text-xs font-medium text-[#f3f3f3]">
        AI configuration
      </h3>
      <ul class="space-y-1 text-[11px] text-[#a5a5a8]">
        <li>Provider: <span class="text-[#f3f3f3]">{{ providerLabel }}</span></li>
        <li>Initialized: {{ chat.providerInitialized ? 'yes' : 'no' }}</li>
        <li v-if="chat.providerModel">
          Model: <span class="text-[#f3f3f3]">{{ chat.providerModel }}</span>
        </li>
        <li
          v-if="chat.providerMock"
          class="text-[#d6a348]"
        >
          Mock mode (not real inference)
        </li>
      </ul>
    </section>
  </aside>
</template>
