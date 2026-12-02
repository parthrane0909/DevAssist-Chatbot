<script setup lang="ts">
import { onMounted } from 'vue'

import ChatWindow from './components/ChatWindow.vue'
import ContextPanel from './components/ContextPanel.vue'
import LibraryPanel from './components/LibraryPanel.vue'
import Sidebar from './components/Sidebar.vue'
import UtilityRail from './components/UtilityRail.vue'
import { useChatStore } from './stores/chatStore'
import { useSession } from './composables/useSession'

const chat = useChatStore()
const { initialize } = useSession()

onMounted(() => {
  void initialize()
})
</script>

<template>
  <!-- Full dark viewport: [ left sidebar | main chat | right utility rail ] -->
  <div class="flex h-screen w-screen overflow-hidden bg-[#050605] text-[#f3f3f3]">
    <!-- mobile drawer overlay -->
    <button
      v-if="chat.sidebarOpen"
      type="button"
      class="fixed inset-0 z-20 bg-black/50 md:hidden"
      aria-label="Close menu"
      @click="chat.toggleSidebar()"
    />
    <Sidebar
      class="max-md:fixed max-md:inset-y-0 max-md:left-0 max-md:z-30 max-md:h-screen"
      :class="chat.sidebarOpen ? '' : 'max-md:hidden'"
      @toggle-library="chat.toggleKnowledge()"
      @toggle-context="chat.toggleContext()"
    />

    <!-- Library (knowledge base) -->
    <LibraryPanel v-if="chat.knowledgeOpen" />

    <!-- Main conversation workspace (dominant) -->
    <ChatWindow class="flex min-h-0 min-w-0 flex-1 flex-col" />

    <!-- Context (optional drawer; retrieved sources / provider) -->
    <ContextPanel
      v-if="chat.contextOpen"
      class="max-lg:fixed max-lg:inset-y-0 max-lg:right-14 max-lg:z-30 max-lg:h-screen"
    />

    <!-- Narrow right utility rail -->
    <UtilityRail />
  </div>
</template>
