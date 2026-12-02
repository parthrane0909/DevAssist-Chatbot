<script setup lang="ts">
import { ref } from 'vue'

import { useChatStore } from '../stores/chatStore'
import { useSession } from '../composables/useSession'

const chat = useChatStore()
const { newSession, switchSession } = useSession()

const collapsed = ref(false)
const libraryOpen = ref(false) // Categories uses store draftPrefill; Library toggled here

// Real DevAssist programming categories → functional frontend prompt starters.
const CATEGORIES: Array<{ label: string; prompt: string }> = [
  { label: 'Algorithms & DSA', prompt: 'Help me with an algorithm / data-structures problem: ' },
  { label: 'Debugging', prompt: 'Help me debug this code: ' },
  { label: 'Programming Languages', prompt: 'Explain this programming language feature: ' },
  { label: 'System Design', prompt: 'Help me design a system: ' },
  { label: 'Database & SQL', prompt: 'Help me with a database / SQL question: ' },
  { label: 'Web Development', prompt: 'Help me with a web development task: ' },
]

function prefill(text: string): void {
  chat.prefill(text)
}

const emit = defineEmits<{ 'toggle-library': []; 'toggle-context': [] }>()
</script>

<template>
  <aside
    class="flex shrink-0 flex-col gap-2 border-r border-[#202023] bg-[#080909] p-3 transition-[width] duration-200"
    :class="collapsed ? 'w-16' : 'w-[240px]'"
    aria-label="Navigation and chat history"
  >
    <!-- Brand + collapse -->
    <header class="flex items-center justify-between gap-2 px-1 py-1">
      <div class="flex min-w-0 items-center gap-2">
        <span
          class="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#17301a] font-mono text-xs text-[#5bf955]"
          aria-hidden="true"
        >&lt;/&gt;</span>
        <span
          v-if="!collapsed"
          class="truncate text-[14px] font-semibold text-[#f3f3f3]"
        >DevAssist</span>
      </div>
      <button
        type="button"
        class="rounded-md p-1 text-[#a5a5a8] hover:bg-[#1c1c1e] hover:text-white"
        :aria-label="collapsed ? 'Expand sidebar' : 'Collapse sidebar'"
        :title="collapsed ? 'Expand' : 'Collapse'"
        @click="collapsed = !collapsed"
      >
        <svg
          width="15"
          height="15"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><path d="M15 18l-6-6 6-6" /></svg>
      </button>
    </header>

    <!-- New Chat -->
    <button
      type="button"
      class="flex h-[42px] items-center justify-center gap-2 rounded-[10px] bg-[#5bf955] text-[13px] font-semibold text-[#080909] transition-colors hover:bg-[#46df42]"
      data-testid="nav-new-session"
      aria-label="New chat"
      @click="newSession()"
    >
      <svg
        width="16"
        height="16"
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2.5"
        aria-hidden="true"
      ><path d="M12 5v14M5 12h14" /></svg>
      <span v-if="!collapsed">New Chat</span>
    </button>

    <!-- Main navigation -->
    <nav
      class="flex flex-col gap-0.5"
      aria-label="Main"
    >
      <button
        type="button"
        class="flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13px] text-[#b7b7ba] hover:bg-[#1c1c1e] hover:text-white"
        aria-label="Explore"
        @click="chat.prefill('')"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><circle
          cx="11"
          cy="11"
          r="7"
        /><path d="m21 21-4.3-4.3" /></svg><span v-if="!collapsed">Explore</span>
      </button>
      <button
        type="button"
        class="flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13px] text-[#b7b7ba] hover:bg-[#1c1c1e] hover:text-white"
        aria-label="Categories"
        :aria-expanded="libraryOpen"
        @click="libraryOpen = !libraryOpen"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><rect
          x="3"
          y="3"
          width="7"
          height="7"
        /><rect
          x="14"
          y="3"
          width="7"
          height="7"
        /><rect
          x="3"
          y="14"
          width="7"
          height="7"
        /><rect
          x="14"
          y="14"
          width="7"
          height="7"
        /></svg><span v-if="!collapsed">Categories</span>
      </button>
      <!-- Categories: real prompt starters (no fake backend) -->
      <ul
        v-if="libraryOpen && !collapsed"
        class="ml-4 mt-0.5 flex flex-col gap-0.5 border-l border-[#202023] pl-2"
      >
        <li
          v-for="c in CATEGORIES"
          :key="c.label"
        >
          <button
            type="button"
            class="w-full rounded-md px-2 py-1.5 text-left text-[12px] text-[#a5a5a8] hover:bg-[#1c1c1e] hover:text-white"
            @click="prefill(c.prompt)"
          >
            {{ c.label }}
          </button>
        </li>
      </ul>
      <button
        type="button"
        class="flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13px] text-[#b7b7ba] hover:bg-[#1c1c1e] hover:text-white"
        aria-label="Library"
        :aria-pressed="chat.knowledgeOpen"
        @click="emit('toggle-library'); chat.toggleKnowledge()"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><path d="M4 4h16v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z" /><path d="M4 4l4-2h8l4 2" /></svg>
        <span v-if="!collapsed">Library</span><span
          v-if="!collapsed && chat.documentCount"
          class="ml-auto text-[11px] text-[#77777d]"
        >{{ chat.documentCount }}</span>
      </button>
    </nav>

    <!-- Chats (real sessions; title from first user message) -->
    <div
      v-if="!collapsed"
      class="mt-2 flex min-h-0 flex-1 flex-col"
    >
      <h2 class="px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-[#77777d]">
        Chats
      </h2>
      <ul class="flex flex-col gap-0.5 overflow-y-auto">
        <li
          v-for="s in chat.sessions"
          :key="s.id"
        >
          <button
            type="button"
            class="flex h-9 w-full items-center rounded-lg px-2.5 text-left text-[12.5px] transition-colors"
            :class="s.id === chat.sessionId ? 'bg-[#242427] text-[#f3f3f3]' : 'text-[#a5a5a8] hover:bg-[#1c1c1e] hover:text-white'"
            :title="s.title"
            @click="switchSession(s.id)"
          >
            <span class="truncate">{{ s.title }}</span>
          </button>
        </li>
        <li
          v-if="chat.sessions.length === 0"
          class="px-2.5 py-1 text-[11px] text-[#77777d]"
        >
          No conversations yet
        </li>
      </ul>
    </div>

    <!-- Bottom -->
    <footer class="mt-auto flex items-center justify-between border-t border-[#202023] pt-2">
      <span class="flex items-center gap-2 px-1">
        <span
          class="flex h-6 w-6 items-center justify-center rounded-full bg-[#222225] text-[11px] text-[#a5a5a8]"
          aria-hidden="true"
        >D</span>
        <span
          v-if="!collapsed"
          class="text-[12px] text-[#a5a5a8]"
        >DevAssist</span>
      </span>
      <button
        type="button"
        class="rounded-md p-1.5 text-[#a5a5a8] hover:bg-[#1c1c1e] hover:text-white"
        aria-label="Context"
        @click="emit('toggle-context')"
      >
        <svg
          width="15"
          height="15"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        ><circle
          cx="12"
          cy="12"
          r="9"
        /><path d="M12 8v4M12 16h.01" /></svg>
      </button>
    </footer>
  </aside>

  <!-- Library drawer (knowledge base) handled by parent -->
</template>
