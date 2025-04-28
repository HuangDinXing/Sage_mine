<script setup lang="ts">
  import { ref, watch, nextTick } from 'vue';
  // Import Message from rag model instead of ChatMessage from chat model
  import type { Message } from '@/models/rag';
  import ChatMessageItem from './ChatMessageItem.vue';
  import { Icon } from '@iconify/vue';

  const props = defineProps<{
    messages: Message[];
    loading: boolean;
  }>();

  const chatContainer = ref<HTMLElement | null>(null);

  function scrollToBottom() {
    nextTick(() => {
      if (chatContainer.value) {
        chatContainer.value.scrollTop = chatContainer.value.scrollHeight;
      }
    });
  }

  // Watch for changes to scroll down
  watch(() => [props.messages, props.loading], scrollToBottom, { deep: true });

  // Scroll on mount if container exists
  watch(chatContainer, newVal => {
    if (newVal) {
      scrollToBottom();
    }
  });
</script>

<template>
  <v-container fluid class="chat-area flex-grow-1" style="overflow-y: auto" ref="chatContainer">
    <v-row justify="center">
      <v-col cols="12" md="10" lg="8">
        <div v-if="messages.length === 0 && !loading" class="text-center text-grey-darken-1 pa-8">
          <div class="d-flex justify-center align-center ga-3">
            <h1 class="font-weight-black" style="letter-spacing: 0.1em">Ask My Thesis</h1>
            <Icon icon="mage:message-dots" :width="48" :height="48" />
          </div>
        </div>

        <!-- Update v-for to use index as key -->
        <ChatMessageItem v-for="(message, index) in messages" :key="index" :message="message" />

        <div v-if="loading" class="d-flex justify-start align-start mb-4">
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
</template>

<style scoped>
  .chat-area {
    background-color: #f9f9f9;
    padding-bottom: 20px;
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
