<script setup lang="ts">
import { useToast } from '../composables/useToast'

const { messages, remove } = useToast()
</script>

<template>
  <div class="toast-stack" aria-live="polite">
    <button
      v-for="message in messages"
      :key="message.id"
      class="toast"
      :data-kind="message.kind"
      type="button"
      @click="remove(message.id)"
    >
      {{ message.text }}
    </button>
  </div>
</template>

<style scoped>
.toast {
  border: 0;
  text-align: left;
  cursor: pointer;
}
</style>
