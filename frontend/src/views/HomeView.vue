<script setup lang="ts">
  import ChatWindow from '@/components/ChatWindow.vue';
  import ChatInput from '@/components/ChatInput.vue';
  import ChatSidebar from '@/components/ChatSidebar.vue';
  import { useChat } from '@/composables/useChat';

  const { messages, isLoading, sendMessage } = useChat();
</script>

<template>
  <v-layout class="app-layout">
    <ChatSidebar />

    <v-main class="main-content">
      <ChatWindow :messages="messages" :loading="isLoading" />
      <ChatInput :loading="isLoading" @send-message="sendMessage" />
    </v-main>
  </v-layout>
</template>

<style scoped>
  .app-layout {
    height: 100vh;
    overflow: hidden;
  }

  .main-content {
    display: flex;
    flex-direction: column;
    height: 100vh;
    max-height: 100vh;
  }
</style>
