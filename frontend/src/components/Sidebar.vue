<script setup lang="ts">
import DocumentList from './DocumentList.vue'
import UploadPanel from './UploadPanel.vue'
</script>

<template>
  <aside class="flex flex-col gap-6 bg-slate-900/70 p-5">
    <!-- Branding -->
    <header class="flex items-center gap-3">
      <div
        class="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-indigo-600 font-mono text-sm font-bold text-white"
        aria-hidden="true"
      >
        &lt;/&gt;
      </div>
      <div class="min-w-0">
        <h1 class="text-lg font-semibold tracking-tight text-white">
          DevAssist
        </h1>
        <p class="text-xs text-slate-400">
          Programming assistant
        </p>
      </div>
    </header>

    <!-- Upload -->
    <section class="flex flex-col gap-3">
      <h2 class="text-xs font-semibold uppercase tracking-wider text-slate-400">
        Knowledge base
      </h2>
      <UploadPanel />
    </section>

    <!-- Documents -->
    <section class="flex min-h-0 flex-1 flex-col gap-3">
      <h2 class="text-xs font-semibold uppercase tracking-wider text-slate-400">
        Documents
      </h2>
      <DocumentList />
    </section>

    <footer class="text-[11px] leading-relaxed text-slate-500">
      Answers are grounded in your uploaded documents when relevant. Documents are held in
      memory only and disappear when the server restarts.
    </footer>
  </aside>
</template>
