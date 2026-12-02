<script setup lang="ts">
import { useChatStore } from '../stores/chatStore'
import DocumentList from './DocumentList.vue'
import UploadPanel from './UploadPanel.vue'

const chat = useChatStore()
</script>

<template>
  <section
    class="flex w-64 shrink-0 flex-col gap-3 border-l border-[#202023] bg-[#080909] p-3 max-lg:fixed max-lg:inset-y-0 max-lg:left-[240px] max-lg:z-30 max-lg:h-screen"
    aria-label="Knowledge base"
  >
    <header class="flex items-center justify-between">
      <h2 class="text-[12px] font-semibold uppercase tracking-wider text-[#77777d]">
        Knowledge base
      </h2>
      <button
        type="button"
        class="rounded p-1 text-[#a5a5a8] hover:bg-[#1c1c1e] hover:text-white"
        aria-label="Close library"
        @click="chat.toggleKnowledge()"
      >
        <svg
          width="13"
          height="13"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><path d="M18 6 6 18M6 6l12 12" /></svg>
      </button>
    </header>
    <p class="text-[11px] leading-relaxed text-[#77777d]">
      Add programming references. Upload PDF, TXT, or Markdown files to give DevAssist additional context. <span class="text-[#a5a5a8]">{{ chat.documentCount }} document(s) indexed</span>
    </p>
    <UploadPanel />
    <div class="flex min-h-0 flex-1 flex-col">
      <DocumentList />
    </div>
    <p class="text-[10px] leading-relaxed text-[#55555a]">
      PDF/TXT/MD · 5 MB max · in-memory (cleared on restart)
    </p>
  </section>
</template>
