"use client"

import { useCallback, useEffect, useRef, useState } from "react"

import { useTranslations } from "next-intl"

import { useChat } from "@/features/thesis-editor/hooks/chat/use-chat"
import { useConversations } from "@/features/thesis-editor/hooks/chat/use-conversations"
import { useAutoScroll } from "@/hooks/use-auto-scroll"
import type { Conversation, Message } from "@/types/models"

const CHAT_NAMESPACE = "thesisEditor.chat"

const byNewest = (a: Conversation, b: Conversation): number =>
  new Date(b.created_at ?? 0).getTime() - new Date(a.created_at ?? 0).getTime()

// Owns the chat panel's session: conversation selection, the local message log,
// SSE streaming subscriptions, and the send/create/delete handlers. The view
// (chat-preview) only renders what this returns.
export function useChatSession(thesisId: string) {
  const t = useTranslations(CHAT_NAMESPACE)
  const [selectedConversationId, setSelectedConversationId] = useState("")
  const [messages, setMessages] = useState<Message[]>([])
  const [error, setError] = useState<string | null>(null)
  const [isStreaming, setIsStreaming] = useState(false)
  const scrollAreaRef = useRef<HTMLDivElement>(null)

  const { scrollToBottom } = useAutoScroll(scrollAreaRef, { threshold: 100, behavior: "smooth" })

  // The DOM updates a tick after state, so defer the scroll to the next frame.
  const scrollSoon = useCallback(() => {
    setTimeout(() => {
      scrollToBottom(true)
    }, 0)
  }, [scrollToBottom])

  const { taskStatus, canSendMessage, sendChatMessage, onChatMessage, onChatStream, onChatError } =
    useChat()

  const {
    useGetThesisConversations,
    useGetConversationHistory,
    createConversation,
    deleteConversation,
    isDeleteLoading,
    isCreateLoading,
  } = useConversations()

  const {
    data: conversations,
    isLoading: isConversationsLoading,
    error: conversationsError,
  } = useGetThesisConversations(thesisId)

  const { data: conversationHistory } = useGetConversationHistory(selectedConversationId)

  // Auto-select the latest conversation once the list loads.
  useEffect(() => {
    if (conversations === undefined) return
    if (conversations.length === 0) {
      setSelectedConversationId("")
    } else if (selectedConversationId === "") {
      setSelectedConversationId([...conversations].sort(byNewest)[0].id)
    }
  }, [conversations, selectedConversationId])

  // Mirror the selected conversation's history into the local message log.
  useEffect(() => {
    if (conversationHistory !== undefined && conversationHistory.length > 0) {
      setMessages(conversationHistory)
      scrollSoon()
    } else {
      setMessages([])
    }
  }, [conversationHistory, selectedConversationId, scrollSoon])

  // Subscribe to streamed agent output for the active session.
  useEffect(() => {
    const unsubscribeMessage = onChatMessage((message: string) => {
      setMessages((prev) => [...prev, { type: "ai", content: message }])
      scrollSoon()
    })

    const unsubscribeStream = onChatStream((update) => {
      if (update.type === "start") {
        setIsStreaming(true)
        setMessages((prev) => [...prev, { type: "ai", content: "" }])
      } else if (update.type === "chunk") {
        setMessages((prev) => {
          const next = [...prev]
          const last = next[next.length - 1]
          next[next.length - 1] = { ...last, content: last.content + update.text }
          return next
        })
      } else {
        setIsStreaming(false)
      }
      scrollSoon()
    })

    const unsubscribeError = onChatError((errorMessage: string) => {
      setError(errorMessage)
    })

    return () => {
      unsubscribeMessage()
      unsubscribeStream()
      unsubscribeError()
    }
  }, [onChatMessage, onChatStream, onChatError, scrollSoon])

  const runSend = async (text: string): Promise<void> => {
    if (!canSendMessage) {
      setError(t("waitForTask"))
      return
    }

    setMessages((prev) => [...prev, { type: "human", content: text }])
    setError(null)
    scrollSoon()

    try {
      await sendChatMessage(thesisId, selectedConversationId, text)
    } catch (err) {
      setError(err instanceof Error ? err.message : t("sendMessageFailed"))
    }
  }

  const runStart = async (): Promise<void> => {
    setError(null)
    const created = await createConversation({
      name: t("newConversationName", { date: new Date().toLocaleString() }),
      thesis_id: thesisId,
    })
    if (created !== null) {
      setSelectedConversationId(created.id)
      setMessages([])
    }
  }

  const runRemove = async (conversationId: string): Promise<void> => {
    const success = await deleteConversation(conversationId)
    if (!success || selectedConversationId !== conversationId) return

    setMessages([])
    // Pick the next conversation from the current (pre-refetch) list so the
    // auto-select effect cannot re-select the just-deleted one from stale data.
    const remaining = (conversations ?? []).filter((c) => c.id !== conversationId).sort(byNewest)
    setSelectedConversationId(remaining[0]?.id ?? "")
  }

  // Fire-and-forget handlers: the runners catch their own surfaced errors, so
  // the view calls these as plain void callbacks.
  return {
    conversations: conversations ?? [],
    isConversationsLoading,
    conversationsError,
    selectedConversationId,
    selectConversation: setSelectedConversationId,
    messages,
    taskStatus,
    isStreaming,
    canSendMessage,
    error,
    sendMessage: (text: string): void => {
      runSend(text).catch(() => undefined)
    },
    startConversation: (): void => {
      runStart().catch(() => undefined)
    },
    removeConversation: (conversationId: string): void => {
      runRemove(conversationId).catch(() => undefined)
    },
    isDeleteLoading,
    isCreateLoading,
    scrollAreaRef,
  }
}
