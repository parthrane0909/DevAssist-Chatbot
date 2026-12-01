<script setup lang="ts">
import { onMounted } from 'vue'

import ChatWindow from './components/ChatWindow.vue'
import Sidebar from './components/Sidebar.vue'
import { useSession } from './composables/useSession'

const { initialize } = useSession()

onMounted(() => {
  void initialize()
})
</script>

<template>
  <div class="flex min-h-screen flex-col bg-slate-950 text-slate-100 md:h-screen md:flex-row md:overflow-hidden">
    <Sidebar class="border-b border-slate-800 md:w-80 md:shrink-0 md:border-b-0 md:border-r md:overflow-y-auto" />
    <ChatWindow class="flex min-h-0 flex-1 flex-col md:overflow-hidden" />
  </div>
</template>
