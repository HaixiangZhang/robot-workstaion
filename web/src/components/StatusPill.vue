<script setup lang="ts">
import { computed } from 'vue'

import { statusLabels } from '../lib/format'

const props = defineProps<{ status: string }>()
const label = computed(() => statusLabels[props.status] || props.status)
</script>

<template>
  <span class="status-pill" :data-status="status">
    <span class="dot"></span>
    {{ label }}
  </span>
</template>
