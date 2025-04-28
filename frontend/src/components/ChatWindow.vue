<script setup lang="ts">
  import { ref, watch, nextTick } from 'vue';
  import ChatMessageItem from './ChatMessageItem.vue';
  import ChatInput from './ChatInput.vue';
  import { Icon } from '@iconify/vue';
  import { useChat } from '@/composables/useChat';

  const { messages, isLoading, sendMessage } = useChat();

  const chatContainer = ref<HTMLElement | null>(null);

  function scrollToBottom() {
    nextTick(() => {
      if (chatContainer.value) {
        chatContainer.value.scrollTop = chatContainer.value.scrollHeight;
      }
    });
  }

  // Watch the messages and loading state from the composable
  watch(() => [messages.value, isLoading.value], scrollToBottom, { deep: true });

  watch(chatContainer, newVal => {
    if (newVal) {
      scrollToBottom();
    }
  });
</script>

<template>
  <div class="chat-window-wrapper">
    <div class="chat-scroll-area" ref="chatContainer">
      <v-container fluid class="chat-area flex-grow-1">
        <v-row justify="center">
          <v-col cols="12" md="10" lg="8">
            <!-- Use messages and isLoading from useChat -->
            <div
              v-if="messages.length === 0 && !isLoading"
              class="text-center text-grey-darken-1 pa-8"
            >
              <div class="d-flex justify-center align-center ga-3">
                <h1 class="font-weight-black" style="letter-spacing: 0.1em">Ask My Thesis</h1>
                <Icon icon="mage:message-dots" :width="48" :height="48" />
              </div>
            </div>

            <!-- Use messages from useChat -->
            <ChatMessageItem v-for="(message, index) in messages" :key="index" :message="message" />

            <!-- Use isLoading from useChat -->
            <div v-if="isLoading" class="d-flex justify-start align-start mb-4">
              <v-avatar color="grey-lighten-2" size="36" class="mr-3 mt-1 flex-shrink-0">
                <Icon icon="mage:robot" :width="24" :height="24" />
              </v-avatar>
              <v-skeleton-loader
                type="paragraph@2"
                :boilerplate="false"
                class="flex-grow-1 mt-1"
                max-width="85%"
              ></v-skeleton-loader>
            </div>
          </v-col>
        </v-row>
      </v-container>
    </div>
    <ChatInput :loading="isLoading" @send-message="sendMessage" class="chat-input-component" />
  </div>
</template>

<style scoped>
  .chat-window-wrapper {
    position: relative;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  .chat-scroll-area {
    flex-grow: 1;
    overflow-y: auto;
    padding-bottom: 150px;
    box-sizing: border-box;
  }

  .chat-area {
    padding-bottom: 20px;
  }

  .chat-input-component {
    position: absolute;
    bottom: 0;
    left: 0;
    width: 100%;
    z-index: 1;
  }

  .v-skeleton-loader {
    background-color: transparent;
    border-radius: 12px;
  }
  .v-skeleton-loader :deep(.v-skeleton-loader__paragraph .v-skeleton-loader__text) {
    background-color: rgba(0, 0, 0, 0.08);
    height: 1.2em;
    margin-bottom: 0.6em;
  }
</style>
