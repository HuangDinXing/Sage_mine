"use client"

import { useEffect, useRef, useState } from "react"

import { AlertCircle, Loader2, MessageSquare, Plus, Send, Trash2, WifiOff } from "lucide-react"
import { useTranslations } from "next-intl"

import { Message as MessageComponent } from "@/components/thesis-editor/chat/message"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { useConversationApi } from "@/hooks/conversation/use-conversation-api"
import { useAutoScroll } from "@/hooks/use-auto-scroll"
import { useWebSocket } from "@/hooks/websocket/use-unified-websocket"
import { cn } from "@/lib/utils"
import { TaskStatus } from "@/lib/websocket/types"
import type { Conversation, Message, Thesis } from "@/types/models"

interface ChatPreviewProps {
  thesis: Thesis
}

// Constants
const MESSAGE_PREVIEW_LENGTH = 10
const CONVERSATION_ID_PREVIEW_LENGTH = 8
const CHAT_NAMESPACE = "thesisEditor.chat"

// Status message translation keys (resolved with t() inside components)
const STATUS_MESSAGES = {
  PREPARING: "preparing",
  AI_THINKING: "aiThinking",
  RESPONSE_FAILED: "responseFailed",
  TASK_FAILED: "taskFailed",
  CONNECTION_LOST: "connectionLost",
  ASK_THESIS: "askThesisPlaceholder",
  CONNECTING: "connecting",
  SEND_MESSAGE: "sendMessage",
} as const

// Helper function to render welcome screen
const WelcomeScreen = ({
  onStartConversation,
  isLoading,
}: {
  onStartConversation: () => void
  isLoading: boolean
}) => {
  const t = useTranslations(CHAT_NAMESPACE)

  return (
    <div className="flex h-full items-center justify-center">
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <MessageSquare className="mb-6 h-16 w-16 text-muted-foreground" />
        <h3 className="mb-2 text-xl font-semibold">{t("welcomeTitle")}</h3>
        <p className="mb-6 max-w-md text-sm text-muted-foreground">{t("welcomeDescription")}</p>
        <Button className="mb-4" disabled={isLoading} onClick={onStartConversation}>
          {isLoading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {t("creatingConversation")}
            </>
          ) : (
            <>
              <Plus className="mr-2 h-4 w-4" />
              {t("startNewConversation")}
            </>
          )}
        </Button>
      </div>
    </div>
  )
}

// Helper function to render conversation dropdown
const ConversationDropdown = ({
  conversations,
  onDeleteConversation,
  onNewConversation,
  onSelectConversation,
  isDeleteLoading,
}: {
  conversations: Conversation[]
  onDeleteConversation: (id: string) => Promise<void>
  onNewConversation: () => void
  onSelectConversation: (id: string) => void
  isDeleteLoading: boolean
}) => {
  const t = useTranslations(CHAT_NAMESPACE)

  const handleDeleteClick = (e: React.MouseEvent, conversationId: string): void => {
    e.stopPropagation()
    onDeleteConversation(conversationId)
  }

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
        {conversations.map(conversation => (
          <DropdownMenuItem
            key={conversation.id}
            className="flex items-center justify-between"
            onClick={() => onSelectConversation(conversation.id)}
          >
            <span className="flex-1 truncate">
              {conversation.name ||
                t("conversationFallbackName", {
                  id: conversation.id.slice(0, CONVERSATION_ID_PREVIEW_LENGTH),
                })}
            </span>
            <Button
              className="ml-2 h-6 w-6 p-0 hover:bg-destructive/10 hover:text-destructive"
              disabled={isDeleteLoading}
              size="sm"
              variant="ghost"
              onClick={e => {
                handleDeleteClick(e, conversation.id)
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

// Helper function to render placeholder message
const PlaceholderMessage = ({ taskStatus }: { taskStatus: TaskStatus | null }) => {
  const t = useTranslations(CHAT_NAMESPACE)

  const getPlaceholderContent = (
    status: TaskStatus | null
  ): {
    message: string
    icon: React.ReactNode
    className: string
  } | null => {
    switch (status) {
      case TaskStatus.PENDING:
        return {
          message: t(STATUS_MESSAGES.PREPARING),
          icon: <Loader2 className="h-4 w-4 animate-spin" />,
          className: "text-muted-foreground",
        }
      case TaskStatus.RUNNING:
        return {
          message: t(STATUS_MESSAGES.AI_THINKING),
          icon: <Loader2 className="h-4 w-4 animate-spin" />,
          className: "text-muted-foreground",
        }
      case TaskStatus.FAILED:
        return {
          message: t(STATUS_MESSAGES.RESPONSE_FAILED),
          icon: <AlertCircle className="h-4 w-4 text-destructive" />,
          className: "text-destructive",
        }
      case TaskStatus.COMPLETED:
      case null:
      default:
        return null
    }
  }

  const placeholderData = getPlaceholderContent(taskStatus)

  if (!placeholderData) return null

  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] px-4 py-3">
        <div className="flex items-center space-x-2">
          {placeholderData.icon}
          <p className={cn("text-sm", placeholderData.className)}>{placeholderData.message}</p>
        </div>
      </div>
    </div>
  )
}

// Helper function to render message list
const MessageList = ({
  messages,
  taskStatus,
}: {
  messages: Message[]
  taskStatus: TaskStatus | null
}) => (
  <>
    {messages.map((message, index) => {
      const messageId = `${message.type}-${message.content.slice(0, MESSAGE_PREVIEW_LENGTH)}-${index}`
      // Convert backend format to frontend format
      let messageType: "user" | "assistant"
      if (message.type === "human") {
        messageType = "user"
      } else if (message.type === "ai") {
        messageType = "assistant"
      } else {
        messageType = "assistant"
      }

      return <MessageComponent key={messageId} content={message.content} type={messageType} />
    })}

    {/* Chat Message Placeholder - 顯示在對話記錄最下方 */}
    <PlaceholderMessage taskStatus={taskStatus} />
  </>
)

// eslint-disable-next-line complexity
export function ChatPreview({ thesis }: ChatPreviewProps) {
  const t = useTranslations(CHAT_NAMESPACE)
  const [selectedConversationId, setSelectedConversationId] = useState<string>("")
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [error, setError] = useState<string | null>(null)
  const scrollAreaRef = useRef<HTMLDivElement>(null)

  // Auto scroll hook
  const { scrollToBottom } = useAutoScroll(scrollAreaRef, {
    threshold: 100,
    behavior: "smooth",
  })

  // 使用統一的 WebSocket
  const {
    isConnecting,
    isDisconnected,
    taskStatus,
    canSendMessage,
    sendChatMessage,
    onChatMessage,
    onChatError,
  } = useWebSocket()

  // Keep REST API for other operations
  const {
    useGetThesisConversations,
    useGetConversationHistory,
    createConversation,
    deleteConversation,
    isDeleteLoading,
    isCreateLoading,
  } = useConversationApi()

  // Load conversations for the thesis
  const {
    data: conversations,
    isLoading: isConversationsLoading,
    error: conversationsError,
  } = useGetThesisConversations(thesis.id)

  // Load conversation history for selected conversation
  const { data: conversationHistory, error: _historyError } =
    useGetConversationHistory(selectedConversationId)

  // Auto-select the latest conversation when conversations load
  useEffect(() => {
    if (conversations?.length && selectedConversationId === "") {
      const sortedConversations = [...conversations].sort((a, b) => {
        const dateA = new Date(a.created_at ?? 0).getTime()
        const dateB = new Date(b.created_at ?? 0).getTime()
        return dateB - dateA
      })
      const latestConversation = sortedConversations[0]
      if (latestConversation.id) {
        setSelectedConversationId(latestConversation.id)
      }
    } else if (conversations?.length === 0) {
      setSelectedConversationId("")
    }
  }, [conversations, selectedConversationId])

  // Set messages from conversation history
  useEffect(() => {
    if (conversationHistory?.length) {
      setMessages(conversationHistory)

      setTimeout(() => {
        scrollToBottom(true)
      }, 0) // 等待 DOM 更新
    } else if (selectedConversationId !== "") {
      setMessages([])
    } else {
      setMessages([])
    }
  }, [conversationHistory, selectedConversationId, scrollToBottom])

  // Listen for WebSocket messages from backend
  useEffect(() => {
    const unsubscribeMessage = onChatMessage((message: string) => {
      const aiMessage: Message = { type: "ai", content: message }
      setMessages(prev => [...prev, aiMessage])
      // 當使用者接收到新訊息時自動滾動
      setTimeout(() => {
        scrollToBottom(true)
      }, 0) // 等待 DOM 更新
    })

    const unsubscribeError = onChatError((errorMessage: string) => {
      setError(errorMessage)
    })

    return () => {
      unsubscribeMessage()
      unsubscribeError()
    }
  }, [onChatMessage, onChatError, scrollToBottom])

  // Helper function to get input placeholder text
  const getInputPlaceholder = (): string => {
    if (isDisconnected) return t(STATUS_MESSAGES.CONNECTION_LOST)
    return t(STATUS_MESSAGES.ASK_THESIS)
  }

  // Helper function to determine input styles
  const getInputStyles = (): string =>
    isDisconnected ? "border-destructive bg-destructive/10" : ""

  // Helper function to determine if button should be disabled
  const isButtonDisabled = (): boolean => !canSendMessage || input.trim() === ""

  // Helper function to determine if input should be disabled
  const isInputDisabled = (): boolean => isDisconnected || taskStatus === TaskStatus.FAILED

  const handleSendMessage = async (message: string = input) => {
    // Check if we can send message (WebSocket connected and task completed or null)
    if (!canSendMessage) {
      if (isDisconnected) {
        setError(t("waitForReconnection"))
      } else if (taskStatus && taskStatus !== TaskStatus.COMPLETED) {
        setError(t("waitForTask"))
      }
      return
    }

    const userMessage: Message = { type: "human", content: message }
    setMessages(prev => [...prev, userMessage])
    setInput("")
    setError(null)

    // 當使用者送出訊息時自動滾動到底部 (情況3)
    setTimeout(() => {
      scrollToBottom(true) // 強制滾動
    }, 0) // 等待 DOM 更新

    try {
      // Send message via WebSocket (will start polling task status automatically)
      await sendChatMessage(thesis.id, selectedConversationId, message)
    } catch (err) {
      console.error("Error sending message:", err)
      setError(err instanceof Error ? err.message : t("sendMessageFailed"))
    }
  }

  const handleNewConversation = async () => {
    setError(null)
    try {
      const newConversation = await createConversation({
        name: t("newConversationName", { date: new Date().toLocaleString() }),
        thesis_id: thesis.id,
      })
      if (newConversation?.id) {
        setSelectedConversationId(newConversation.id)
        setMessages([])
      }
    } catch (err) {
      console.error("Error creating conversation:", err)
      setError(t("createConversationFailed"))
    }
  }

  const handleDeleteConversation = async (conversationId: string) => {
    const success = await deleteConversation(conversationId)
    if (success && selectedConversationId === conversationId) {
      setMessages([])
      // Immediately pick the next conversation from the current (pre-refetch) list,
      // excluding the deleted one. This prevents the auto-select effect from firing
      // with stale data and re-selecting the just-deleted conversation.
      const remaining = (conversations ?? []).filter(c => c.id !== conversationId)
      const sorted = [...remaining].sort(
        (a, b) => new Date(b.created_at ?? 0).getTime() - new Date(a.created_at ?? 0).getTime()
      )
      setSelectedConversationId(sorted[0]?.id ?? "")
    }
  }

  // Loading and error states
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

  if (conversationsError) {
    return (
      <div className="flex h-full items-center justify-center p-4">
        <Alert className="max-w-md" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{t("loadConversationsFailed")}</AlertDescription>
        </Alert>
      </div>
    )
  }

  const hasConversations = Boolean(conversations?.length)
  const showWelcome = !hasConversations
  const showEmptyConversation = Boolean(selectedConversationId) && messages.length === 0
  const showInput = Boolean(selectedConversationId)

  return (
    <div className="flex h-full flex-col">
      {/* Conversation Selector - Only show when conversations exist */}
      {Boolean(hasConversations) && (
        <div className="border-b px-4 py-2">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-medium">
              {selectedConversationId
                ? (conversations?.find(c => c.id === selectedConversationId)?.name ??
                  t("conversationFallbackName", {
                    id: selectedConversationId.slice(0, CONVERSATION_ID_PREVIEW_LENGTH),
                  }))
                : t("selectConversation")}
            </h3>
            <ConversationDropdown
              conversations={conversations ?? []}
              isDeleteLoading={isDeleteLoading}
              onDeleteConversation={handleDeleteConversation}
              onNewConversation={handleNewConversation}
              onSelectConversation={setSelectedConversationId}
            />
          </div>
        </div>
      )}

      {/* Chat Messages */}
      <ScrollArea ref={scrollAreaRef} className="flex-1 p-4 [&>div>div]:!block">
        <div className="space-y-4">
          {/* Show welcome screen when no conversations exist */}
          {Boolean(showWelcome) && (
            <WelcomeScreen
              isLoading={isCreateLoading}
              onStartConversation={handleNewConversation}
            />
          )}

          {/* Show empty conversation state */}
          {Boolean(showEmptyConversation) && (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <MessageSquare className="mb-4 h-12 w-12 text-muted-foreground" />
              <p className="text-lg font-medium">{t("startConversationTitle")}</p>
              <p className="text-sm text-muted-foreground">{t("startConversationDescription")}</p>
            </div>
          )}

          {/* Show messages */}
          {messages.length > 0 && <MessageList messages={messages} taskStatus={taskStatus} />}
        </div>
      </ScrollArea>

      {/* Connection Status */}
      {Boolean(isDisconnected) && (
        <div className="px-4">
          <Alert className="mb-4" variant="destructive">
            <WifiOff className="h-4 w-4" />
            <AlertDescription>{t("reconnecting")}</AlertDescription>
          </Alert>
        </div>
      )}

      {/* Error Display */}
      {Boolean(error) && (
        <div className="px-4">
          <Alert className="mb-4" variant="destructive">
            <AlertCircle className="h-4 w-4" />
            <AlertDescription>{error}</AlertDescription>
          </Alert>
        </div>
      )}

      {/* Input Area - Only show when a conversation is selected */}
      {Boolean(showInput) && (
        <div className="border-t p-4">
          <form
            className="flex gap-2"
            onSubmit={e => {
              e.preventDefault()
              handleSendMessage()
            }}
          >
            <Textarea
              className={cn("flex-1 min-h-[40px] max-h-[120px]", getInputStyles())}
              disabled={isInputDisabled()}
              placeholder={getInputPlaceholder()}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault()
                  handleSendMessage()
                }
              }}
            />
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    disabled={isButtonDisabled()}
                    size="icon"
                    type="submit"
                    variant={isDisconnected ? "destructive" : "default"}
                  >
                    {(() => {
                      if (isConnecting) {
                        return <Loader2 className="h-4 w-4 animate-spin" />
                      }
                      if (isDisconnected) {
                        return <WifiOff className="h-4 w-4" />
                      }
                      return <Send className="h-4 w-4" />
                    })()}
                    <span className="sr-only">{t(STATUS_MESSAGES.SEND_MESSAGE)}</span>
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>
                    {(() => {
                      if (isConnecting) {
                        return t(STATUS_MESSAGES.CONNECTING)
                      }
                      if (isDisconnected) {
                        return t("connectionLostTooltip")
                      }
                      if (taskStatus === TaskStatus.PENDING) {
                        return t(STATUS_MESSAGES.PREPARING)
                      }
                      if (taskStatus === TaskStatus.RUNNING) {
                        return t(STATUS_MESSAGES.AI_THINKING)
                      }
                      if (taskStatus === TaskStatus.FAILED) {
                        return t("taskFailedTooltip")
                      }
                      return t(STATUS_MESSAGES.SEND_MESSAGE)
                    })()}
                  </p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </form>
        </div>
      )}
    </div>
  )
}
