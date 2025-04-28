<script setup lang="ts">
  import { ref, watch, computed } from 'vue';
  import type { Conversation } from '@/models/rag';

  const props = defineProps<{
    modelValue: boolean;
    conversation: Conversation | null;
    loading: boolean;
  }>();

  const emit = defineEmits(['update:modelValue', 'save']);

  const newName = ref('');
  const dialogVisible = computed({
    get: () => props.modelValue,
    set: value => emit('update:modelValue', value),
  });

  watch(
    () => props.conversation,
    currentConversation => {
      if (currentConversation) {
        newName.value = currentConversation.name;
      }
    }
  );

  function save() {
    if (newName.value.trim() && props.conversation && newName.value !== props.conversation.name) {
      emit('save', newName.value.trim());
    } else {
      close();
    }
  }

  function close() {
    newName.value = props.conversation?.name || '';
    emit('update:modelValue', false);
  }
</script>

<template>
  <v-dialog v-model="dialogVisible" persistent max-width="400px">
    <v-card v-if="conversation" :loading="loading" rounded="lg" class="pa-2">
      <v-card-title>
        <span class="text-h6">重新命名對話</span>
      </v-card-title>
      <v-card-text class="pa-4">
        <v-text-field
          v-model="newName"
          label="新的對話名稱"
          variant="outlined"
          required
          autofocus
          :disabled="loading"
          @keydown.enter="save"
        ></v-text-field>
      </v-card-text>
      <v-card-actions>
        <v-spacer></v-spacer>
        <v-btn color="grey darken-1" @click="close" :disabled="loading">取消</v-btn>
        <v-btn
          color="blue darken-1"
          @click="save"
          :disabled="loading || !newName.trim() || newName === conversation.name"
        >
          儲存
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
