<script setup lang="ts">
  import { computed } from 'vue';
  import { marked } from 'marked';
  import DOMPurify from 'dompurify';
  import type { ChatMessage } from '@/models/chat';
  import { Icon } from '@iconify/vue';

  const props = defineProps<{
    message: ChatMessage;
  }>();
  const parseMarkdown = (content: string) => {
    marked.setOptions({
      gfm: true,
      breaks: true,
    });
    const html = marked.parse(content) as string;
    return DOMPurify.sanitize(html);
  };

  const formattedTimestamp = computed(() => {
    if (!props.message.timestamp) return '';
    return props.message.timestamp.toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  });

  const isUser = computed(() => props.message.role === 'user');
  const avatarIcon = computed(() => (isUser.value ? 'mage:user' : 'mage:robot'));
  const avatarColor = computed(() => (isUser.value ? 'indigo-lighten-4' : 'grey-lighten-2'));
  const messageAlignment = computed(() => (isUser.value ? 'align-end' : 'align-start'));
  const cardVariant = computed(() => (isUser.value ? 'elevated' : 'text'));
  const cardColor = computed(() => (isUser.value ? 'blue-lighten-5' : 'transparent')); // Note: This might be overridden by CSS
</script>

<template>
  <div :class="['message-wrapper', messageAlignment, 'mb-4']">
    <div v-if="message.timestamp" class="timestamp text-caption text-grey-darken-1 mb-1">
      {{ formattedTimestamp }}
    </div>
    <div :class="['d-flex', isUser ? 'justify-end' : 'justify-start']">
      <v-avatar
        :color="avatarColor"
        size="36"
        :class="['mt-1', 'flex-shrink-0', isUser ? 'ml-3 order-1' : 'mr-3 order-0']"
      >
        <Icon :icon="avatarIcon" :width="24" :height="24" />
      </v-avatar>

      <v-card
        :variant="cardVariant"
        :color="cardColor"
        elevation="0"
        class="message-card order-0"
        :class="{ 'user-card': isUser, 'assistant-card': !isUser }"
      >
        <v-card-text
          class="pa-3 message-content"
          :class="{ 'user-text-padding': isUser, 'assistant-text-padding': !isUser }"
          v-html="parseMarkdown(message.content)"
        ></v-card-text>
      </v-card>
    </div>
  </div>
</template>

<style scoped>
  .message-wrapper {
    display: flex;
    flex-direction: column;
  }

  .timestamp {
    align-self: inherit;
    margin-left: 0;
    margin-right: 0;
  }

  .message-wrapper.align-start .timestamp {
    margin-left: 52px;
  }

  .message-wrapper.align-end .timestamp {
    margin-right: 52px;
  }

  .message-card {
    border-radius: 12px !important;
    word-wrap: break-word;
    overflow-wrap: break-word;
    hyphens: auto;
    order: 0;
  }

  .user-card {
    background-color: #e3f2fd;
    border-radius: 12px !important;
  }

  .assistant-card {
    background-color: #f0f0f0;
    border-radius: 12px !important;
  }

  .message-content {
    line-height: 1.6;
    color: #333;
    font-size: 0.95rem;
  }

  .user-text-padding {
    padding: 12px !important;
  }
  .assistant-text-padding {
    padding: 12px !important;
  }

  .message-content :deep(p:last-child) {
    margin-bottom: 0;
  }
  .message-content :deep(p) {
    margin-bottom: 0.75rem;
  }
  .message-content :deep(ul),
  .message-content :deep(ol) {
    padding-left: 1.5rem;
    margin-bottom: 0.75rem;
  }
  .message-content :deep(li) {
    margin-bottom: 0.25rem;
  }
  .message-content :deep(strong) {
    font-weight: 600;
  }
  .message-content :deep(em) {
    font-style: italic;
  }
  .message-content :deep(pre) {
    background-color: #1e1e1e;
    border-radius: 6px;
    overflow-x: auto;
    color: #d4d4d4;
    font-family: Consolas, Monaco, 'Andale Mono', 'Ubuntu Mono', monospace;
    font-size: 0.875rem;
    white-space: pre;
    padding: 14px;
    margin: 0.75rem 0;
    border: 1px solid #333;
  }
  .message-content :deep(code) {
    font-family: Consolas, Monaco, 'Andale Mono', 'Ubuntu Mono', monospace;
  }
  .message-content :deep(p > code),
  .message-content :deep(li > code) {
    background-color: rgba(0, 0, 0, 0.06);
    padding: 0.15em 0.4em;
    border-radius: 4px;
    font-size: 0.875em;
  }
  .message-content :deep(pre code) {
    background-color: transparent;
    padding: 0;
    border-radius: 0;
    color: inherit;
    font-size: inherit;
  }
</style>
