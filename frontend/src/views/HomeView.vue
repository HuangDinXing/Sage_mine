<script setup lang="ts">
  import { ref } from 'vue';
  import type { ChatMessage } from '@/models/chat';
  import type { Query } from '@/models/rag';
  import { query as fetchAiResponse } from '@/services/ragApi';
  import ChatWindow from '@/components/ChatWindow.vue';
  import ChatInput from '@/components/ChatInput.vue';

  const currentMessages = ref<ChatMessage[]>([]);
  const isLoading = ref(false);

  async function handleSendMessage(payload: { text: string; file?: File }) {
    const { text, file } = payload;
    if ((!text && !file) || isLoading.value) return;

    if (text) {
      const userMessage: ChatMessage = {
        id: Date.now(),
        role: 'user',
        content: text + (file ? ` (檔案: ${file.name})` : ''),
        timestamp: new Date(),
      };
      currentMessages.value.push(userMessage);
    } else if (file) {
      const userMessage: ChatMessage = {
        id: Date.now(),
        role: 'user',
        content: `已上傳檔案: ${file.name}`,
        timestamp: new Date(),
      };
      currentMessages.value.push(userMessage);
    }

    isLoading.value = true;
    try {
      const queryData: Query = {
        text: text,
        user_id: 'default-user', //TODO
        file: file,
      };

      const aiContent = await fetchAiResponse(queryData);

      currentMessages.value.push({
        id: Date.now() + 1,
        role: 'assistant',
        content: aiContent,
        timestamp: new Date(),
      });
    } catch (error) {
      console.error('Error in handleSendMessage:', error);
      currentMessages.value.push({
        id: Date.now() + 1,
        role: 'assistant',
        content: '抱歉，處理您的請求時發生錯誤。',
        timestamp: new Date(),
      });
    } finally {
      isLoading.value = false;
    }
  }
</script>

<template>
  <v-layout class="app-layout">
    <v-main class="main-content">
      <ChatWindow :messages="currentMessages" :loading="isLoading" />
      <ChatInput :loading="isLoading" @send-message="handleSendMessage" />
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
    background-color: #f9f9f9;
  }
</style>

<style>
  body {
    overflow: hidden;
  }
</style>
