import { ref, watch, readonly, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import type { Query, Message, ConversationDetail, RagQueryResponse } from '@/models/rag';
import { query as fetchAiResponse, getConversationDetail } from '@/services/ragApi';
import eventBus from '@/eventBus';

export function useChat() {
  const currentMessages = ref<Message[]>([]);
  const isLoading = ref(false);
  const route = useRoute();
  const router = useRouter();

  // --- Private Functions ---

  async function _loadConversation(conversationId: string) {
    console.log(`Loading conversation with ID: ${conversationId}`);
    isLoading.value = true;
    currentMessages.value = [];
    try {
      const conversationDetail: ConversationDetail = await getConversationDetail(conversationId);
      currentMessages.value = conversationDetail.messages;
    } catch (error) {
      console.error(`Error fetching history for ${conversationId}:`, error);
      currentMessages.value = [
        {
          type: 'ai',
          content: `載入對話時發生錯誤: ${error instanceof Error ? error.message : '未知錯誤'}`,
        },
      ];
      if (route.name !== 'new-chat') {
        router.replace({ name: 'new-chat' });
      }
    } finally {
      isLoading.value = false;
    }
  }

  function _resetChatState() {
    console.log('Resetting chat state...');
    currentMessages.value = [];
    isLoading.value = false;
  }

  // --- Watcher ---

  watch(
    () => route.params.id,
    async newId => {
      const conversationId = typeof newId === 'string' ? newId : null;
      if (conversationId) {
        await _loadConversation(conversationId);
      } else {
        _resetChatState();
        // Ensure URL reflects the new chat state if not already there
        if (route.name !== 'new-chat') {
          router.replace({ name: 'new-chat' });
        }
      }
    },
    { immediate: true }
  );

  // --- Public Methods ---

  async function sendMessage(payload: { text: string; file?: File }) {
    const { text, file } = payload;
    if ((!text && !file) || isLoading.value) return;

    const currentConversationId = typeof route.params.id === 'string' ? route.params.id : undefined;

    // Optimistically add user message
    if (text) {
      currentMessages.value.push({
        type: 'human',
        content: text + (file ? ` (檔案: ${file.name})` : ''),
      });
    } else if (file) {
      currentMessages.value.push({
        type: 'human',
        content: `已上傳檔案: ${file.name}`,
      });
    }

    isLoading.value = true;
    const isNewConversation = !currentConversationId;

    try {
      const queryData: Query = {
        text: text,
        conversation_id: currentConversationId,
        file: file,
      };

      const response: RagQueryResponse = await fetchAiResponse(queryData);
      const aiContent = response.answer;

      if (isNewConversation && response.conversation?.id) {
        const newConversationId = response.conversation.id;
        console.log(`Started new conversation with ID: ${newConversationId}`);

        eventBus.emit('conversation-created', newConversationId);

        // Navigate and let the watcher handle loading
        router.replace({ name: 'conversation', params: { id: newConversationId } });
      } else if (!isNewConversation) {
        currentMessages.value.push({ type: 'ai', content: aiContent });
      } else {
        console.error("New conversation created but API didn't return conversation ID.");
        throw new Error('Server error: Could not retrieve new conversation ID.');
      }
    } catch (error) {
      console.error('Error in sendMessage:', error);
      const errorMessage = error instanceof Error ? error.message : '處理您的請求時發生未知錯誤。';
      currentMessages.value.push({
        type: 'ai',
        content: errorMessage,
      });
    } finally {
      isLoading.value = false;
    }
  }

  function startNewChat() {
    // Navigate only if not already on the new chat route.
    // The watcher will handle resetting the state.
    if (route.name !== 'new-chat') {
      router.push({ name: 'new-chat' });
    }
  }

  // --- Return Values ---
  return {
    messages: computed(() => currentMessages.value),
    isLoading: readonly(isLoading),
    sendMessage,
    startNewChat,
  };
}
