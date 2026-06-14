import type { Conversation } from "@/types/models"

export const CONVERSATION_ID_PREVIEW_LENGTH = 8

type Translate = (key: string, values?: Record<string, string>) => string

// A conversation's display name, falling back to a short id when unnamed.
export const resolveConversationName = (conversation: Conversation, t: Translate): string =>
  conversation.name !== ""
    ? conversation.name
    : t("conversationFallbackName", {
        id: conversation.id.slice(0, CONVERSATION_ID_PREVIEW_LENGTH),
      })
