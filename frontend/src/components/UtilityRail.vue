<script setup lang="ts">
import { useChatStore } from '../stores/chatStore'

const chat = useChatStore()
// Only real, supported destinations — no fake billing/plugins/notifications.
</script>

<template>
  <nav
    class="flex w-[60px] shrink-0 flex-col items-center gap-2 border-l border-[#202023] bg-[#080909] py-3"
    aria-label="Utilities"
  >
    <!-- Knowledge base -->
    <button
      type="button"
      class="flex h-9 w-9 items-center justify-center rounded-lg text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
      aria-label="Knowledge base"
      title="Knowledge base"
      data-testid="nav-knowledge"
      @click="chat.toggleKnowledge()"
    >
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        aria-hidden="true"
      ><path d="M4 4h16v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z" /><path d="M4 4l4-2h8l4 2" /></svg>
    </button>
    <!-- Context / retrieved sources -->
    <button
      type="button"
      class="flex h-9 w-9 items-center justify-center rounded-lg text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
      aria-label="Context"
      title="Context"
      data-testid="nav-context"
      :aria-pressed="chat.contextOpen"
      @click="chat.toggleContext()"
    >
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        aria-hidden="true"
      ><rect
        x="3"
        y="3"
        width="18"
        height="18"
        rx="2"
      /><path d="M15 3v18" /></svg>
    </button>
    <!-- Help / about DevAssist -->
    <button
      type="button"
      class="flex h-9 w-9 items-center justify-center rounded-lg text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
      aria-label="About DevAssist"
      title="About DevAssist"
      @click="chat.prefill('')"
    >
      <svg
        width="18"
        height="18"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        aria-hidden="true"
      ><circle
        cx="12"
        cy="12"
        r="9"
      /><path d="M9.2 9a2.8 2.8 0 1 1 4.9 1.9c-.9.9-1.9 1.4-1.9 2.6M12 17h.01" /></svg>
    </button>
  </nav>
</template>
