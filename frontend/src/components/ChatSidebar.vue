<script setup lang="ts">
  import { onMounted, onUnmounted, reactive, computed } from 'vue';
  import { useRouter, useRoute } from 'vue-router';
  import type { Conversation, UpdateConversationPayload } from '@/models/rag';
  import { getAllConversations, updateConversation, deleteConversation } from '@/services/ragApi';
  import { Icon } from '@iconify/vue';
  import RenameConversationDialog from './RenameConversationDialog.vue';
  import DeleteConversationDialog from './DeleteConversationDialog.vue';
  import eventBus from '@/eventBus';

  const listState = reactive({
    conversations: [] as Conversation[],
    loading: false,
    error: null as string | null,
  });

  const dialogState = reactive({
    renameVisible: false,
    deleteVisible: false,
    selected: null as Conversation | null,
    loading: false,
  });

  const router = useRouter();
  const route = useRoute();

  const currentConversationIdFromRoute = computed(() => {
    const idParam = route.params.id;
    return typeof idParam === 'string' ? idParam : null;
  });

  // --- Event Bus Listener ---
  const handleConversationCreated = (newConversationId: string) => {
    console.log(`Sidebar received conversation-created event for ID: ${newConversationId}`);
    fetchConversations();
  };

  onMounted(async () => {
    await fetchConversations();
    eventBus.on('conversation-created', handleConversationCreated);
  });

  onUnmounted(() => {
    eventBus.off('conversation-created', handleConversationCreated);
  });

  // --- Data Fetching ---
  async function fetchConversations() {
    listState.loading = true;
    listState.error = null;
    try {
      listState.conversations = await getAllConversations();
    } catch (err) {
      listState.error = err instanceof Error ? err.message : 'An unknown error occurred.';
      listState.conversations = [];
    } finally {
      listState.loading = false;
    }
  }

  // --- Navigation ---
  function createNewChat() {
    if (route.name !== 'new-chat') {
      router.push({ name: 'new-chat' });
    }
  }

  function navigateToConversation(conversationId: string) {
    if (currentConversationIdFromRoute.value !== conversationId) {
      router.push({ name: 'conversation', params: { id: conversationId } });
    }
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
    } catch (err) {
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
      const wasActive = currentConversationIdFromRoute.value === conversationId;
      await deleteConversation(conversationId);
      listState.conversations = listState.conversations.filter(c => c.id !== conversationId);

      if (wasActive && route.name !== 'new-chat') {
        router.push({ name: 'new-chat' });
      }
    } catch (err) {
      console.error('Error deleting conversation:', err);
      alert(`刪除對話時發生錯誤: ${err instanceof Error ? err.message : err}`);
    } finally {
      dialogState.loading = false;
      dialogState.deleteVisible = false;
      dialogState.selected = null;
    }
  }

  defineExpose({ fetchConversations });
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
          :active="conversation.id === currentConversationIdFromRoute"
          @click="navigateToConversation(conversation.id)"
          link
          border
          rounded="lg"
          color="primary"
          active-class="border-primary border-opacity-100"
          class="mb-2"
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
