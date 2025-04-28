<script setup lang="ts">
  import { ref } from 'vue';
  import type { Query, Message, ConversationDetail } from '@/models/rag';
  import { query as fetchAiResponse, getConversationDetail } from '@/services/ragApi';
  import ChatWindow from '@/components/ChatWindow.vue';
  import ChatInput from '@/components/ChatInput.vue';
  import ChatSidebar from '@/components/ChatSidebar.vue';

  const currentMessages = ref<Message[]>([]);
  const isLoading = ref(false);
  const currentConversationId = ref<string | undefined>(undefined);
  const sidebarRef = ref<InstanceType<typeof ChatSidebar> | null>(null);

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
    const isNewConversation = !currentConversationId.value;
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
        // If a new conversation was created, refresh the sidebar list
        if (isNewConversation) {
          await sidebarRef.value?.fetchConversations();
        }
      }

      currentMessages.value.push({ type: 'ai', content: aiContent });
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

  function handleNewChat() {
    console.log('Creating new chat...');
    currentMessages.value = [];
    currentConversationId.value = undefined;
    // TODO: Clear input, maybe deselect in sidebar visually if needed
  }

  async function handleSelectChat(conversationId: string) {
    console.log(`Selecting chat with ID: ${conversationId}`);
    isLoading.value = true; // Show loading while fetching history
    currentMessages.value = []; // Clear previous messages
    currentConversationId.value = conversationId;
    try {
      const conversationDetail: ConversationDetail = await getConversationDetail(conversationId);
      currentMessages.value = conversationDetail.messages;
      // Optionally update conversation name display if needed
    } catch (error) {
      console.error(`Error fetching history for ${conversationId}:`, error);
      currentMessages.value = [
        {
          type: 'ai',
          content: `Error loading conversation: ${error instanceof Error ? error.message : 'Unknown error'}`,
        },
      ];
    } finally {
      isLoading.value = false;
    }
  }

  // Function to handle updates from sidebar (e.g., after delete/rename)
  function handleConversationsUpdated() {
    // Potentially check if the currently selected conversation was deleted/updated
    // For now, just log it
    console.log('Sidebar conversations updated.');
    // Example: If current chat was deleted, start a new one
    // if (currentConversationId.value && !sidebarRef.value?.state.conversations.some(c => c.id === currentConversationId.value)) {
    //   handleNewChat();
    // }
  }
</script>

<template>
  <v-layout class="app-layout">
    <!-- Add ref to Sidebar and listen for updates -->
    <ChatSidebar
      ref="sidebarRef"
      @new-chat="handleNewChat"
      @select-conversation="handleSelectChat"
      @conversations-updated="handleConversationsUpdated"
    />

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
