<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import { useDocuments } from '../composables/useDocuments'
import { sendChatMessage } from '../services/chatSocket'
import { useChatStore } from '../stores/chatStore'

const chat = useChatStore()
const { uploadFiles } = useDocuments()
const draft = ref('')
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const fileRef = ref<HTMLInputElement | null>(null)
const moreOpen = ref(false)

// Real DevAssist programming shortcuts — populate the composer; user can edit.
// NOT separate AI modes; backend/provider + programming-only prompt unchanged.
const SHORTCUTS = [
  { label: 'Explain', icon: '💡', prefix: 'Explain: ' },
  { label: 'Code', icon: '</>', prefix: 'Write code: ' },
  { label: 'Debug', icon: '🐛', prefix: 'Help me debug: ' },
  { label: 'System Design', icon: '🧩', prefix: 'System design: ' },
]
const MORE = ['Optimize this code', 'Explain time complexity', 'Review this implementation', 'Write unit tests']

function insertPrefix(prefix: string): void {
  draft.value = draft.value.startsWith(prefix) ? draft.value : prefix + draft.value
  void nextTick(() => textareaRef.value?.focus())
}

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

// Receive prefill from sidebar categories / empty-state suggestions / rail.
watch(
  () => chat.draftPrefill,
  (value) => {
    if (value === null) return
    if (value === '') { textareaRef.value?.focus(); chat.clearPrefill(); return }
    draft.value = value
    chat.clearPrefill()
    void nextTick(() => textareaRef.value?.focus())
  },
)

function onPickFiles(event: Event): void {
  const input = event.target as HTMLInputElement
  if (input.files) void uploadFiles(input.files)
  input.value = ''
}

watch(
  () => chat.messages.length,
  () => void nextTick(() => textareaRef.value?.focus()),
)
</script>

<template>
  <div class="border-t border-[#242427] bg-[#151515] p-4">
    <div class="mx-auto max-w-[1080px]">
      <div class="rounded-2xl border border-[#303034] bg-[#222225] p-3 shadow-[0_2px_8px_rgba(0,0,0,0.35)] focus-within:border-[#5bf955]">
        <textarea
          ref="textareaRef"
          v-model="draft"
          rows="1"
          data-testid="chat-input"
          placeholder="Ask DevAssist about code, debugging, algorithms, or system design... (Enter to send, Shift+Enter for a new line)"
          class="max-h-40 min-h-[44px] w-full resize-none bg-transparent px-1.5 py-1.5 text-sm text-[#f3f3f3] placeholder-[#77777d] focus:outline-none"
          :disabled="chat.generating"
          @keydown="onKeydown"
        />

        <!-- Feature toolbar: real DevAssist prompt shortcuts; no fake Web search / voice -->
        <div class="mt-1 flex flex-wrap items-center gap-1.5">
          <button
            v-for="s in SHORTCUTS"
            :key="s.label"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-lg border border-[#303034] bg-[#1c1c1e] px-2.5 py-1 text-[12px] text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
            :title="s.label"
            @click="insertPrefix(s.prefix)"
          >
            <span
              aria-hidden="true"
              class="text-[11px]"
            >{{ s.icon }}</span><span>{{ s.label }}</span>
          </button>

          <div class="relative">
            <button
              type="button"
              class="rounded-lg border border-[#303034] bg-[#1c1c1e] px-2.5 py-1 text-[12px] text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
              aria-label="More"
              :aria-expanded="moreOpen"
              @click="moreOpen = !moreOpen"
            >
              More
            </button>
            <ul
              v-if="moreOpen"
              class="absolute bottom-full left-0 z-10 mb-1 w-52 rounded-lg border border-[#303034] bg-[#222225] p-1 shadow-[0_5px_14px_rgba(0,0,0,0.4)]"
            >
              <li
                v-for="m in MORE"
                :key="m"
              >
                <button
                  type="button"
                  class="w-full rounded-md px-2 py-1.5 text-left text-[12px] text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
                  @click="insertPrefix(m + ' '); moreOpen = false"
                >
                  {{ m }}
                </button>
              </li>
            </ul>
          </div>

          <div class="ml-auto flex items-center gap-1.5">
            <!-- Attachment: invokes existing upload flow (PDF/TXT/MD, 5 MB) -->
            <button
              type="button"
              class="rounded-lg border border-[#303034] bg-[#1c1c1e] px-2.5 py-1.5 text-[#a5a5a8] hover:bg-[#29292c] hover:text-white"
              aria-label="Attach file"
              title="Attach file"
              @click="fileRef?.click()"
            >
              <svg
                width="15"
                height="15"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                aria-hidden="true"
              ><path d="M21.4 11.05 12.25 20.2a5 5 0 0 1-7.07-7.07l9.2-9.19a3 3 0 0 1 4.24 4.24l-9.2 9.19a1 1 0 0 1-1.41-1.41l8.49-8.49" /></svg>
            </button>
            <input
              ref="fileRef"
              type="file"
              class="hidden"
              accept=".pdf,.txt,.md"
              multiple
              data-testid="composer-file-input"
              @change="onPickFiles"
            >

            <!-- Send (green); no fake voice/mic; uses existing send handler -->
            <button
              type="button"
              data-testid="send-button"
              class="inline-flex min-h-9 items-center justify-center gap-1.5 rounded-lg bg-[#5bf955] px-3 text-[12px] font-semibold text-[#080909] transition-colors hover:bg-[#46df42] disabled:cursor-not-allowed disabled:bg-[#55555a] disabled:text-[#a5a5a8]"
              :disabled="chat.generating || draft.trim().length === 0"
              aria-label="Send"
              @click="submit"
            >
              <span v-if="chat.generating">Generating…</span>
              <svg
                v-else
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="2"
                aria-hidden="true"
              ><path d="m22 2-7 20-4-9-9-4z" /><path d="M22 2 11 13" /></svg>
            </button>
          </div>
        </div>
      </div>
      <p class="mt-2 text-[11px] text-[#77777d]">
        DevAssist answers software-engineering questions only. Send = real message; shortcuts only populate the composer.
      </p>
    </div>
  </div>
</template>
