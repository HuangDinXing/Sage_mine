"use client"

import { useTranslations } from "next-intl"

import { ConversationDropdown } from "@/features/thesis-editor/components/chat/conversation-dropdown"
import { resolveConversationName } from "@/features/thesis-editor/lib/chat/resolve-conversation-name"
import type { Conversation } from "@/types/thesis"

interface ConversationHeaderProps {
  conversations: Conversation[]
  selectedConversation: Conversation | undefined
  onSelectConversation: (id: string) => void
  onDeleteConversation: (id: string) => void
  onNewConversation: () => void
  isDeleteLoading: boolean
}

export const ConversationHeader = ({
  conversations,
  selectedConversation,
  onSelectConversation,
  onDeleteConversation,
  onNewConversation,
  isDeleteLoading,
}: ConversationHeaderProps) => {
  const t = useTranslations("thesisEditor.chat")

  return (
    <div className="border-b px-4 py-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium">
          {selectedConversation !== undefined
            ? resolveConversationName(selectedConversation, t)
            : t("selectConversation")}
        </h3>
        <ConversationDropdown
          conversations={conversations}
          isDeleteLoading={isDeleteLoading}
          onDeleteConversation={onDeleteConversation}
          onNewConversation={onNewConversation}
          onSelectConversation={onSelectConversation}
        />
      </div>
    </div>
  )
}
