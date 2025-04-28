<script setup lang="ts">
  import { onMounted, reactive, ref } from 'vue';
  import type { Conversation, UpdateConversationPayload } from '@/models/rag';
  import { getAllConversations, updateConversation, deleteConversation } from '@/services/ragApi';
  import { Icon } from '@iconify/vue';
  import RenameConversationDialog from './RenameConversationDialog.vue';
  import DeleteConversationDialog from './DeleteConversationDialog.vue';

  // Component state for conversations list
  const listState = reactive({
    conversations: [] as Conversation[],
    loading: false,
    error: null as string | null,
  });

  // State for dialogs and actions
  const dialogState = reactive({
    renameVisible: false,
    deleteVisible: false,
    selected: null as Conversation | null,
    loading: false, // Loading state specific to dialog actions
  });

  const currentConversationId = ref<string | null>(null);

  // Update emit event names for clarity
  const emit = defineEmits(['new-chat', 'select-conversation', 'conversations-updated']);

  // Fetch conversations when component mounts
  onMounted(async () => {
    await fetchConversations();
  });

  async function fetchConversations() {
    listState.loading = true;
    listState.error = null;
    try {
      listState.conversations = await getAllConversations();
    } catch (err) {
      listState.error = err instanceof Error ? err.message : 'An unknown error occurred.';
      listState.conversations = [];
      // Consider showing a user-friendly error notification here
    } finally {
      listState.loading = false;
    }
  }

  function createNewChat() {
    currentConversationId.value = null;
    emit('new-chat');
  }

  function selectConversation(conversationId: string) {
    currentConversationId.value = conversationId;
    emit('select-conversation', conversationId);
  }

  // --- Dialog Management ---
  function openRenameDialog(conversation: Conversation) {
    dialogState.selected = conversation;
    dialogState.renameVisible = true;
  }

  function openDeleteDialog(conversation: Conversation) {
    dialogState.selected = conversation;
    dialogState.deleteVisible = true;
  }

  // --- Action Handlers ---
  async function confirmRename(newName: string) {
    if (!dialogState.selected) return;

    dialogState.loading = true;
    try {
      const payload: UpdateConversationPayload = { name: newName };
      const updated = await updateConversation(dialogState.selected.id, payload);
      const index = listState.conversations.findIndex(c => c.id === updated.id);
      if (index !== -1) {
        listState.conversations[index] = updated;
      }
      // If the currently selected conversation was renamed, update the view if necessary
      if (currentConversationId.value === updated.id) {
        // Optionally re-select or update parent state if needed
      }
      emit('conversations-updated'); // Notify parent about the change
    } catch (err) {
      // TODO: Replace alert with a proper notification (e.g., Snackbar)
      console.error('Error renaming conversation:', err);
      alert(`重新命名對話時發生錯誤: ${err instanceof Error ? err.message : err}`);
    } finally {
      dialogState.loading = false;
      dialogState.renameVisible = false;
      dialogState.selected = null;
    }
  }

  async function confirmDelete(conversationId: string) {
    dialogState.loading = true;
    try {
      await deleteConversation(conversationId);
      listState.conversations = listState.conversations.filter(c => c.id !== conversationId);
      // If the deleted conversation was the active one, clear selection
      if (currentConversationId.value === conversationId) {
        currentConversationId.value = null;
        emit('new-chat'); // Or emit a specific event like 'conversation-deleted'
      }
      emit('conversations-updated'); // Notify parent about the change
    } catch (err) {
      // TODO: Replace alert with a proper notification (e.g., Snackbar)
      console.error('Error deleting conversation:', err);
      alert(`刪除對話時發生錯誤: ${err instanceof Error ? err.message : err}`);
    } finally {
      dialogState.loading = false;
      dialogState.deleteVisible = false;
      dialogState.selected = null;
    }
  }

  // Expose fetchConversations to be called from parent if needed
  // Also expose method to clear selection if needed externally
  defineExpose({ fetchConversations, clearSelection: () => (currentConversationId.value = null) });
</script>

<template>
  <v-navigation-drawer permanent width="260">
    <v-list nav>
      <v-list-item class="pa-2 mb-2">
        <v-btn block variant="outlined" @click="createNewChat">開啟新對話</v-btn>
      </v-list-item>

      <v-divider></v-divider>

      <v-list-subheader>對話紀錄</v-list-subheader>

      <!-- Loading Indicator -->
      <v-list-item v-if="listState.loading">
        <v-progress-circular indeterminate size="20" class="mx-auto d-block"></v-progress-circular>
      </v-list-item>

      <!-- Error Message -->
      <v-list-item v-if="listState.error">
        <v-alert type="error" density="compact" variant="tonal">
          {{ listState.error }}
          <v-btn
            size="x-small"
            variant="text"
            @click="fetchConversations"
            icon="mdi-refresh"
          ></v-btn>
        </v-alert>
      </v-list-item>

      <!-- Conversation List -->
      <template v-if="!listState.loading && !listState.error">
        <v-list-item
          v-for="conversation in listState.conversations"
          :key="conversation.id"
          :value="conversation.id"
          :active="conversation.id === currentConversationId"
          @click="selectConversation(conversation.id)"
          link
          border
          rounded="lg"
          color="primary"
          active-class="border-primary border-opacity-100"
          class="mb-1"
        >
          <template v-slot:prepend>
            <Icon icon="mage:message-dots" :width="18" :height="18" />
          </template>
          <v-list-item-title class="text-body-2 ml-3">
            {{ conversation.name }}
          </v-list-item-title>

          <!-- Action Buttons -->
          <template v-slot:append="{ isActive }">
            <template v-if="isActive">
              <v-btn
                icon
                size="x-small"
                variant="text"
                @click.stop="openRenameDialog(conversation)"
                title="重新命名"
              >
                <Icon icon="mage:edit-pen" :width="18" :height="18" />
              </v-btn>
              <v-btn
                icon
                size="x-small"
                variant="text"
                @click.stop="openDeleteDialog(conversation)"
                title="刪除"
              >
                <Icon icon="mage:trash" :width="18" :height="18" />
              </v-btn>
            </template>
          </template>
        </v-list-item>
      </template>

      <!-- No History Message -->
      <v-list-item
        v-if="!listState.loading && !listState.error && listState.conversations.length === 0"
      >
        <v-list-item-title class="text-caption text-grey text-center">
          沒有對話紀錄
        </v-list-item-title>
      </v-list-item>
    </v-list>

    <!-- Dialogs -->
    <RenameConversationDialog
      v-model="dialogState.renameVisible"
      :conversation="dialogState.selected"
      :loading="dialogState.loading"
      @save="confirmRename"
    />
    <DeleteConversationDialog
      v-model="dialogState.deleteVisible"
      :conversation="dialogState.selected"
      :loading="dialogState.loading"
      @delete="confirmDelete"
    />
  </v-navigation-drawer>
</template>
