<script setup lang="ts">
  import { ref } from 'vue';
  import type { Query, Message } from '@/models/rag';
  import { query as fetchAiResponse } from '@/services/ragApi';
  import ChatWindow from '@/components/ChatWindow.vue';
  import ChatInput from '@/components/ChatInput.vue';

  const currentMessages = ref<Message[]>([]);
  const isLoading = ref(false);
  const currentConversationId = ref<string | undefined>(undefined);

  async function handleSendMessage(payload: { text: string; file?: File }) {
    const { text, file } = payload;
    if ((!text && !file) || isLoading.value) return;

    if (text) {
      const userMessage: Message = {
        type: 'human',
        content: text + (file ? ` (檔案: ${file.name})` : ''),
      };
      currentMessages.value.push(userMessage);
    } else if (file) {
      const userMessage: Message = {
        type: 'human',
        content: `已上傳檔案: ${file.name}`,
      };
      currentMessages.value.push(userMessage);
    }

    isLoading.value = true;
    try {
      const queryData: Query = {
        text: text,
        conversation_id: currentConversationId.value,
        file: file,
      };

      const response = await fetchAiResponse(queryData);

      const aiContent = response.answer;

      if (!currentConversationId.value && response.conversation?.id) {
        currentConversationId.value = response.conversation.id;
        console.log(`Started new conversation with ID: ${currentConversationId.value}`);
      }

      currentMessages.value.push({
        type: 'ai',
        content: aiContent,
      });
    } catch (error) {
      console.error('Error in handleSendMessage:', error);
      let errorMessage = '抱歉，處理您的請求時發生錯誤。';
      if (error instanceof Error) {
        errorMessage = error.message;
      }
      currentMessages.value.push({
        type: 'ai',
        content: errorMessage,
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
