<script setup lang="ts">
  import ChatWindow from '@/components/ChatWindow.vue';
  import ChatSidebar from '@/components/ChatSidebar.vue';
</script>

<template>
  <v-layout class="app-layout">
    <ChatSidebar />

    <v-main class="main-content">
      <ChatWindow class="chat-window-container" />
    </v-main>
  </v-layout>
</template>

<style scoped>
  .app-layout {
    height: 100vh;
    overflow: hidden;
  }

  .main-content {
    height: 100vh;
  }

  .chat-window-container {
    height: 100%;
    box-sizing: border-box;
  }
</style>
