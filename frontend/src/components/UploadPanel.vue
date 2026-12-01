<script setup lang="ts">
import { ref } from 'vue'

import { useDocuments } from '../composables/useDocuments'
import { useChatStore } from '../stores/chatStore'

const MAX_FILE_SIZE = 5 * 1024 * 1024 // 5 MiB — mirrors the backend limit
const ALLOWED_EXTENSIONS = ['.pdf', '.txt', '.md']

const chat = useChatStore()
const { uploadFiles } = useDocuments()
const inputRef = ref<HTMLInputElement | null>(null)
const dragging = ref(false)

function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot === -1 ? '' : name.slice(dot).toLowerCase()
}

function clientSideCheck(file: File): string | null {
  if (!ALLOWED_EXTENSIONS.includes(extensionOf(file.name))) {
    return `Unsupported file type — allowed: ${ALLOWED_EXTENSIONS.join(', ')}`
  }
  if (file.size > MAX_FILE_SIZE) {
    return 'File exceeds the 5 MB limit'
  }
  if (file.size === 0) {
    return 'File is empty'
  }
  return null
}

async function handleFiles(files: FileList | File[] | null): Promise<void> {
  if (!files) return
  const list = Array.from(files)
  for (const file of list) {
    const problem = clientSideCheck(file)
    if (problem) {
      chat.upsertUploadStatus({ filename: file.name, state: 'error', error: problem })
    }
  }
  const acceptable = list.filter((file) => clientSideCheck(file) === null)
  if (acceptable.length > 0) {
    await uploadFiles(acceptable)
  }
}

function onInputChange(event: Event): void {
  const target = event.target as HTMLInputElement
  void handleFiles(target.files)
  target.value = '' // allow re-selecting the same file
}

function onDrop(event: DragEvent): void {
  dragging.value = false
  void handleFiles(event.dataTransfer?.files ?? null)
}
</script>

<template>
  <div
    class="rounded-lg border border-dashed border-slate-600 bg-slate-800/40 p-4 text-center transition-colors"
    :class="dragging ? 'border-indigo-400 bg-indigo-500/10' : ''"
    @dragover.prevent="dragging = true"
    @dragleave.prevent="dragging = false"
    @drop.prevent="onDrop"
  >
    <p class="text-sm text-slate-300">
      Drop files here or
      <button
        type="button"
        class="font-medium text-indigo-400 underline-offset-2 hover:text-indigo-300 hover:underline"
        @click="inputRef?.click()"
      >
        browse
      </button>
    </p>
    <p class="mt-1 text-xs text-slate-500">
      PDF, TXT, Markdown · max 5 MB each
    </p>

    <input
      ref="inputRef"
      type="file"
      multiple
      class="hidden"
      accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
      data-testid="file-input"
      @change="onInputChange"
    >

    <!-- Upload status -->
    <ul
      v-if="chat.uploadStatuses.length > 0"
      class="mt-3 flex flex-col gap-2 text-left"
    >
      <li
        v-for="status in chat.uploadStatuses"
        :key="status.filename"
        class="rounded-md bg-slate-900/70 px-3 py-2 text-xs"
        :data-testid="`upload-status-${status.filename}`"
      >
        <div class="flex items-center justify-between gap-2">
          <span class="truncate font-medium text-slate-200">{{ status.filename }}</span>
          <span
            v-if="status.state === 'uploading'"
            class="shrink-0 text-slate-400"
            data-testid="upload-state"
          >
            Processing…
          </span>
          <span
            v-else-if="status.state === 'success'"
            class="shrink-0 text-emerald-400"
            data-testid="upload-state"
          >
            {{ status.chunks }} chunks
          </span>
          <button
            v-else
            type="button"
            class="shrink-0 text-rose-400 hover:text-rose-300"
            data-testid="upload-state"
            aria-label="Dismiss upload error"
            @click="chat.clearUploadStatus(status.filename)"
          >
            Failed
          </button>
        </div>
        <p
          v-if="status.state === 'error' && status.error"
          class="mt-1 text-rose-300"
        >
          {{ status.error }}
        </p>
      </li>
    </ul>
  </div>
</template>
