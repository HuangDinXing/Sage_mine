"use client"

import { MessageSquare } from "lucide-react"
import { useTranslations } from "next-intl"

import { ScrollArea } from "@/components/ui/scroll-area"
import { MessageList } from "@/features/thesis-editor/components/chat/message-list"
import { WelcomeScreen } from "@/features/thesis-editor/components/chat/welcome-screen"
import type { TaskStatus } from "@/features/thesis-editor/lib/chat/sse-client"
import type { Message } from "@/types/thesis"

interface MessageScrollAreaProps {
  scrollAreaRef: React.RefObject<HTMLDivElement | null>
  conversationCount: number
  selectedConversationId: string
  messages: Message[]
  taskStatus: TaskStatus | null
  isStreaming: boolean
  isCreateLoading: boolean
  onStartConversation: () => void
}

export const MessageScrollArea = ({
  scrollAreaRef,
  conversationCount,
  selectedConversationId,
  messages,
  taskStatus,
  isStreaming,
  isCreateLoading,
  onStartConversation,
}: MessageScrollAreaProps) => {
  const t = useTranslations("thesisEditor.chat")

  return (
    <ScrollArea ref={scrollAreaRef} className="flex-1 p-4 [&>div>div]:!block">
      <div className="space-y-4">
        {conversationCount === 0 && (
          <WelcomeScreen isLoading={isCreateLoading} onStartConversation={onStartConversation} />
        )}

        {selectedConversationId !== "" && messages.length === 0 && (
          <div className="flex flex-col items-center justify-center py-8 text-center">
            <MessageSquare className="mb-4 h-12 w-12 text-muted-foreground" />
            <p className="text-lg font-medium">{t("startConversationTitle")}</p>
            <p className="text-sm text-muted-foreground">{t("startConversationDescription")}</p>
          </div>
        )}

        {messages.length > 0 && (
          <MessageList messages={messages} taskStatus={isStreaming ? null : taskStatus} />
        )}
      </div>
    </ScrollArea>
  )
}
