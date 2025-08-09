"use client"

import { useEffect, useRef, useState } from "react"

import { AlertCircle, Loader2, MessageSquare, Plus, Send, Trash2, WifiOff } from "lucide-react"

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
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { useConversationApi } from "@/hooks/conversation/use-conversation-api"
import { useWebSocketChat } from "@/hooks/websocket/use-websocket-chat"
import { cn } from "@/lib/utils"
import type { Conversation, Message, Thesis } from "@/types/models"

interface ChatPreviewProps {
  thesis: Thesis
}

// Constants
const MESSAGE_PREVIEW_LENGTH = 10
const CONVERSATION_ID_PREVIEW_LENGTH = 8

// Helper function to render welcome screen
const WelcomeScreen = ({
  onStartConversation,
  isLoading,
}: {
  onStartConversation: () => void
  isLoading: boolean
}) => (
  <div className="flex h-full items-center justify-center">
    <div className="flex flex-col items-center justify-center py-12 text-center">
      <MessageSquare className="mb-6 h-16 w-16 text-muted-foreground" />
      <h3 className="mb-2 text-xl font-semibold">Welcome to AI Chat</h3>
      <p className="mb-6 max-w-md text-sm text-muted-foreground">
        I&apos;m here to help you improve your thesis. Ask me anything about your research, writing,
        methodology, or structure.
      </p>
      <Button className="mb-4" disabled={isLoading} onClick={onStartConversation}>
        {isLoading ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Creating conversation...
          </>
        ) : (
          <>
            <Plus className="mr-2 h-4 w-4" />
            Start New Conversation
          </>
        )}
      </Button>
    </div>
  </div>
)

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
          New conversation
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
                `Conversation ${conversation.id.slice(0, CONVERSATION_ID_PREVIEW_LENGTH)}`}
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

// Helper function to render message list
const MessageList = ({
  messages,
  isChatLoading,
}: {
  messages: Message[]
  isChatLoading: boolean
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
        messageType = "assistant" // fallback to assistant
      }

      return <MessageComponent key={messageId} content={message.content} type={messageType} />
    })}

    {/* Loading indicator */}
    {Boolean(isChatLoading) && (
      <div className="flex justify-start">
        <div className="max-w-[80%] rounded-lg bg-muted px-4 py-2">
          <div className="flex items-center space-x-2">
            <Loader2 className="h-4 w-4 animate-spin" />
            <p className="text-sm text-muted-foreground">Thinking...</p>
          </div>
        </div>
      </div>
    )}
  </>
)

// eslint-disable-next-line complexity
export function ChatPreview({ thesis }: ChatPreviewProps) {
  const [selectedConversationId, setSelectedConversationId] = useState<string>("")
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [isSending, setIsSending] = useState(false)
  const scrollAreaRef = useRef<HTMLDivElement>(null)

  // WebSocket chat hook for sending messages
  const {
    isConnected,
    isConnecting,
    isDisconnected,
    sendMessage: sendWebSocketMessage,
  } = useWebSocketChat({
    thesisId: thesis.id,
    enabled: true,
  })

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
    } else if (selectedConversationId !== "") {
      setMessages([])
    } else {
      setMessages([])
    }
  }, [conversationHistory, selectedConversationId])

  // Auto scroll to bottom when messages change
  useEffect(() => {
    if (scrollAreaRef.current) {
      const scrollContainer = scrollAreaRef.current.querySelector(
        "[data-radix-scroll-area-viewport]"
      )
      if (scrollContainer) {
        scrollContainer.scrollTop = scrollContainer.scrollHeight
      }
    }
  }, [messages])

  const handleSendMessage = async (message: string = input) => {
    if (!message.trim() || !selectedConversationId) return

    // Check WebSocket connection status
    if (!isConnected) {
      setError("Connection lost. Please wait for reconnection.")
      return
    }

    const userMessage: Message = { type: "human", content: message }
    setMessages(prev => [...prev, userMessage])
    setInput("")
    setError(null)
    setIsSending(true)

    try {
      const response = await sendWebSocketMessage(selectedConversationId, message)

      if (response?.answer) {
        const assistantMessage: Message = { type: "ai", content: response.answer }
        setMessages(prev => [...prev, assistantMessage])
      } else {
        throw new Error("No response received from server")
      }
    } catch (err) {
      console.error("Error sending message:", err)
      setMessages(prev => [
        ...prev,
        {
          type: "ai",
          content: "Sorry, I encountered an error. Please try again.",
        },
      ])
      setError("Failed to send message. Please try again.")
    } finally {
      setIsSending(false)
    }
  }

  const handleNewConversation = async () => {
    setError(null)
    try {
      const newConversation = await createConversation({
        name: `Conversation ${new Date().toLocaleString()}`,
        thesis_id: thesis.id,
      })
      if (newConversation?.id) {
        setSelectedConversationId(newConversation.id)
        setMessages([])
      }
    } catch (err) {
      console.error("Error creating conversation:", err)
      setError("Failed to create new conversation. Please try again.")
    }
  }

  const handleDeleteConversation = async (conversationId: string) => {
    const success = await deleteConversation(conversationId)
    if (success && selectedConversationId === conversationId) {
      setSelectedConversationId("")
      setMessages([])
    }
  }

  // Loading and error states
  if (isConversationsLoading) {
    return (
      <div className="flex h-full items-center justify-center">
        <div className="flex flex-col items-center space-y-4">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          <p className="text-sm text-muted-foreground">Loading conversations...</p>
        </div>
      </div>
    )
  }

  if (conversationsError) {
    return (
      <div className="flex h-full items-center justify-center p-4">
        <Alert className="max-w-md" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Failed to load conversations. Please try refreshing the page.
          </AlertDescription>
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
                  `Conversation ${selectedConversationId.slice(0, CONVERSATION_ID_PREVIEW_LENGTH)}`)
                : "Select a conversation"}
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
              <p className="text-lg font-medium">Start a conversation</p>
              <p className="text-sm text-muted-foreground">
                Ask me anything about your thesis and I&apos;ll help you improve it.
              </p>
            </div>
          )}

          {/* Show messages */}
          {messages.length > 0 && <MessageList isChatLoading={isSending} messages={messages} />}
        </div>
      </ScrollArea>

      {/* Connection Status */}
      {Boolean(isDisconnected) && (
        <div className="px-4">
          <Alert className="mb-4" variant="destructive">
            <WifiOff className="h-4 w-4" />
            <AlertDescription>Connection lost. Reconnecting...</AlertDescription>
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
            <Input
              className={cn("flex-1", isDisconnected && "border-destructive bg-destructive/10")}
              disabled={isSending || isDisconnected}
              placeholder={isDisconnected ? "Connection lost..." : "Ask about your thesis..."}
              value={input}
              onChange={e => setInput(e.target.value)}
            />
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    disabled={isSending || isDisconnected || input.trim() === ""}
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
                    <span className="sr-only">Send message</span>
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>
                    {(() => {
                      if (isConnecting) {
                        return "Connecting..."
                      }
                      if (isDisconnected) {
                        return "Connection lost"
                      }
                      return "Send message"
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
