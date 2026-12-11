<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'

import SideNav from './components/SideNav.vue'
import ToastStack from './components/ToastStack.vue'
import { useStudio } from './stores/studio'

const studio = useStudio()
const route = useRoute()
const pageTitle = computed(() => (route.meta.title as string) || '工作台')

onMounted(() => studio.init())
</script>

<template>
  <div class="app-shell">
    <SideNav />
    <div class="main">
      <header class="topbar">
        <div class="topbar-path">
          <span class="topbar-title">{{ pageTitle }}</span>
        </div>
      </header>
      <main class="content">
        <RouterView />
      </main>
    </div>
    <ToastStack />
  </div>
</template>
