<script setup lang="ts">
  import { ref, computed } from 'vue';
  import { Icon } from '@iconify/vue';
  const props = defineProps<{
    loading: boolean;
  }>();

  const emit = defineEmits<{
    (e: 'send-message', payload: { text: string; file?: File }): void;
  }>();

  const newMessage = ref('');
  const selectedFile = ref<File | null>(null);
  const fileInput = ref<HTMLInputElement | null>(null);

  function submitMessage() {
    const text = newMessage.value.trim();
    if ((text || selectedFile.value) && !props.loading) {
      emit('send-message', { text: text, file: selectedFile.value || undefined });
      newMessage.value = '';
      selectedFile.value = null;
      if (fileInput.value) {
        fileInput.value.value = '';
      }
    }
  }

  function triggerFileInput() {
    fileInput.value?.click();
  }

  function handleFileChange(event: Event) {
    const target = event.target as HTMLInputElement;
    if (target.files && target.files.length > 0) {
      selectedFile.value = target.files[0];
    } else {
      selectedFile.value = null;
    }
  }

  function clearFile() {
    selectedFile.value = null;
    if (fileInput.value) {
      fileInput.value.value = '';
    }
  }

  // Compute chip height dynamically (adjust base height and padding as needed)
  const chipHeight = computed(() => {
    return selectedFile.value ? 40 : 0; // Estimate chip height + margin
  });

  // Compute dynamic padding for textarea
  const textareaPaddingTop = computed(() => {
    return selectedFile.value ? `${chipHeight.value + 8}px` : '16px'; // Add some extra space (8px)
  });
</script>

<template>
  <div class="input-area pa-4 pb-6">
    <v-row justify="center" align="end">
      <v-col cols="12" md="10" lg="8">
        <input
          ref="fileInput"
          type="file"
          @change="handleFileChange"
          style="display: none"
          accept=".pdf"
        />

        <div class="input-wrapper">
          <div v-if="selectedFile" class="selected-file-chip d-flex align-center pa-1 pl-2">
            <Icon icon="mage:file-2" :width="18" :height="18" class="mr-1 file-icon" />
            <span class="text-caption file-name">{{ selectedFile.name }}</span>
            <v-spacer></v-spacer>
            <v-btn
              icon="mdi-close"
              variant="text"
              density="compact"
              size="small"
              @click="clearFile"
              :disabled="loading"
              :ripple="false"
            ></v-btn>
          </div>

          <v-textarea
            v-model="newMessage"
            placeholder="傳送訊息 (Shift + Enter 換行)"
            variant="solo"
            rounded
            elevation="2"
            rows="1"
            max-rows="6"
            auto-grow
            :disabled="loading"
            @keydown.enter.exact.prevent="submitMessage"
            @keydown.shift.enter.exact.prevent="newMessage += '\n'"
            hide-details
            class="chat-input"
            :style="{ '--textarea-padding-top': textareaPaddingTop }"
          >
            <template v-slot:append-inner>
              <v-btn
                icon
                variant="text"
                size="small"
                :disabled="loading"
                @click="triggerFileInput"
                class="attach-button"
                title="上傳檔案"
              >
                <Icon icon="mage:file-upload" :width="24" :height="24" />
              </v-btn>
              <v-btn
                icon
                variant="text"
                size="small"
                :disabled="loading || (!newMessage.trim() && !selectedFile)"
                @click="submitMessage"
                class="send-button"
              >
                <Icon icon="mage:arrow-right-square-fill" :width="24" :height="24" />
              </v-btn>
            </template>
          </v-textarea>
        </div>
        <div class="text-caption text-center text-grey mt-2">Ask My Thesis</div>
      </v-col>
    </v-row>
  </div>
</template>

<style scoped>
  .input-area {
    background: linear-gradient(180deg, rgba(255, 255, 255, 0) 0%, #ffffff 100%);
    border-top: 1px solid transparent; /* Blend edge */
  }

  .chat-input :deep(.v-field) {
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1) !important;
  }

  .chat-input :deep(textarea) {
    line-height: 1.5;
    max-height: 150px;
    overflow-y: auto !important;
    padding-right: 80px;
    padding-top: var(--textarea-padding-top, 8px) !important;
    transition: padding-top 0.2s ease-in-out;
  }

  .attach-button {
    position: absolute;
    right: 44px;
    bottom: 8px;
    color: rgba(0, 0, 0, 0.54);
  }

  .send-button {
    position: absolute;
    right: 8px;
    bottom: 8px;
    color: rgba(0, 0, 0, 0.54);
  }

  .send-button:not(:disabled),
  .attach-button:not(:disabled) {
    color: #1976d2;
  }

  .input-wrapper {
    position: relative;
  }

  .selected-file-chip {
    position: absolute;
    top: 8px;
    left: 12px;
    z-index: 2;
    background-color: #f0f0f0;
    border-radius: 8px;
    max-width: calc(100% - 100px);
    height: 32px;
  }

  .file-icon {
    flex-shrink: 0;
  }

  .file-name {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    display: inline-block;
    vertical-align: middle;
    font-size: 0.8rem;
    line-height: normal;
    margin-right: 4px;
  }

  .clear-button .v-icon {
    font-size: 1rem;
  }
</style>
