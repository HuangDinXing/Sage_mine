"use client"

import { MessageSquare, Plus, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { resolveConversationName } from "@/features/thesis-editor/lib/chat/resolve-conversation-name"
import type { Conversation } from "@/types/thesis"

interface ConversationDropdownProps {
  conversations: Conversation[]
  onDeleteConversation: (id: string) => void
  onNewConversation: () => void
  onSelectConversation: (id: string) => void
  isDeleteLoading: boolean
}

export const ConversationDropdown = ({
  conversations,
  onDeleteConversation,
  onNewConversation,
  onSelectConversation,
  isDeleteLoading,
}: ConversationDropdownProps) => {
  const t = useTranslations("thesisEditor.chat")

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button size="sm" variant="ghost">
          <MessageSquare className="h-4 w-4" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-64">
        <DropdownMenuItem onClick={onNewConversation}>
          <Plus className="mr-2 h-4 w-4" />
          {t("newConversation")}
        </DropdownMenuItem>
        {conversations.length > 0 && <DropdownMenuSeparator />}
        {conversations.map((conversation) => (
          <DropdownMenuItem
            key={conversation.id}
            className="flex items-center justify-between"
            onClick={() => onSelectConversation(conversation.id)}
          >
            <span className="flex-1 truncate">{resolveConversationName(conversation, t)}</span>
            <Button
              className="ml-2 h-6 w-6 p-0 hover:bg-destructive/10 hover:text-destructive"
              disabled={isDeleteLoading}
              size="sm"
              variant="ghost"
              onClick={(e) => {
                e.stopPropagation()
                onDeleteConversation(conversation.id)
              }}
            >
              <Trash2 className="h-3 w-3" />
            </Button>
          </DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
