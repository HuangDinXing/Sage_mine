"use client"

import { AlertCircle, Loader2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { ChatComposer } from "@/features/thesis-editor/components/chat/chat-composer"
import { ConversationHeader } from "@/features/thesis-editor/components/chat/conversation-header"
import { MessageScrollArea } from "@/features/thesis-editor/components/chat/message-scroll-area"
import { useChatSession } from "@/features/thesis-editor/hooks/chat/use-chat-session"
import type { Thesis } from "@/types/thesis"

export function ChatPanel({ thesis }: { thesis: Thesis }) {
  const t = useTranslations("thesisEditor.chat")

  const {
    conversations,
    isConversationsLoading,
    conversationsError,
    selectedConversationId,
    selectConversation,
    messages,
    taskStatus,
    isStreaming,
    canSendMessage,
    error,
    sendMessage,
    startConversation,
    removeConversation,
    isDeleteLoading,
    isCreateLoading,
    scrollAreaRef,
  } = useChatSession(thesis.id)

  if (isConversationsLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          <p className="text-sm text-muted-foreground">{t("loadingConversations")}</p>
        </div>
      </div>
    )
  }

  if (conversationsError != null) {
    return (
      <div className="flex h-full items-center justify-center p-4">
        <Alert className="max-w-md" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{t("loadConversationsFailed")}</AlertDescription>
        </Alert>
      </div>
    )
  }

  const selectedConversation = conversations.find((c) => c.id === selectedConversationId)

  return (
    <div className="flex h-full flex-col">
      {conversations.length > 0 && (
        <ConversationHeader
          conversations={conversations}
          isDeleteLoading={isDeleteLoading}
          selectedConversation={selectedConversation}
          onDeleteConversation={removeConversation}
          onNewConversation={startConversation}
          onSelectConversation={selectConversation}
        />
      )}

      <MessageScrollArea
        conversationCount={conversations.length}
        isCreateLoading={isCreateLoading}
        isStreaming={isStreaming}
        messages={messages}
        scrollAreaRef={scrollAreaRef}
        selectedConversationId={selectedConversationId}
        taskStatus={taskStatus}
        onStartConversation={startConversation}
      />

      {error != null && (
        <div className="px-4">
          <Alert className="mb-4" variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      {selectedConversationId !== "" && (
        <ChatComposer
          canSendMessage={canSendMessage}
          taskStatus={taskStatus}
          onSend={sendMessage}
        />
      )}
    </div>
  )
}
