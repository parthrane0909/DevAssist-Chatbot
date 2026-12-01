<script setup lang="ts">
import { computed } from 'vue'

import { renderMarkdown } from '../services/markdown'

const props = defineProps<{ content: string }>()

const html = computed(() => renderMarkdown(props.content))
</script>

<template>
  <!-- Sanitized by DOMPurify inside renderMarkdown before reaching v-html. -->
  <div
    class="md-content"
    v-html="html"
  />
</template>
