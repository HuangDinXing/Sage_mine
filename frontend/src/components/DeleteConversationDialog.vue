<script setup lang="ts">
  import { computed } from 'vue';
  import type { Conversation } from '@/models/rag';

  const props = defineProps<{
    modelValue: boolean;
    conversation: Conversation | null;
    loading: boolean;
  }>();

  const emit = defineEmits(['update:modelValue', 'delete']);

  const dialogVisible = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value),
  });

  function confirmDelete() {
    if (props.conversation) {
      emit('delete', props.conversation.id);
    }
  }

  function close() {
    emit('update:modelValue', false);
  }
</script>

<template>
  <v-dialog v-model="dialogVisible" persistent max-width="400px">
    <v-card v-if="conversation" :loading="loading" rounded="lg" class="pa-2">
      <v-card-title>
        <span class="text-h6">刪除對話</span>
      </v-card-title>
      <v-card-text class="pa-4">
        您確定要刪除對話
        <span class="font-weight-bold">{{ conversation.name }}</span>
        嗎?
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn color="grey darken-1" @click="close" :disabled="loading">取消</v-btn>
        <v-btn color="red darken-1" @click="confirmDelete" :disabled="loading">刪除</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
