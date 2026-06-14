/**
 * Unified Chat Context for Thesis Editor
 * 透過 POST /agent/chat/ (SSE) 與後端 agent 溝通
 */

"use client"

import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from "react"

import { streamChat, TaskStatus } from "@/features/thesis-editor/lib/chat/sse-client"
import { createApiEndpoint } from "@/lib/api/core"
import { useAuthStore } from "@/store/auth-store"

export type ChatStreamUpdate = { type: "start" } | { type: "chunk"; text: string } | { type: "end" }

interface ChatContextValue {
  // Task state
  taskStatus: TaskStatus | null
  canSendMessage: boolean

  // Chat methods
  sendChatMessage: (thesisId: string, conversationId: string, message: string) => Promise<void>
  onChatMessage: (callback: (message: string) => void) => () => void
  onChatStream: (callback: (update: ChatStreamUpdate) => void) => () => void
  onChatError: (callback: (error: string) => void) => () => void
}

const ChatContext = createContext<ChatContextValue | null>(null)

// Type guards
const isMessageData = (data: unknown): data is { message: string } =>
  data !== null &&
  typeof data === "object" &&
  "message" in data &&
  typeof (data as { message: unknown }).message === "string"

const invokeAll = <T,>(callbacks: Array<(arg: T) => void>, arg: T): void => {
  callbacks.forEach((callback) => {
    try {
      callback(arg)
    } catch (error) {
      console.error("Error in chat event callback:", error)
    }
  })
}

export function ChatProvider({ children }: { children: React.ReactNode }) {
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null)
  const token = useAuthStore((state) => state.token)

  // Callback refs
  const chatMessageCallbacksRef = useRef<Array<(message: string) => void>>([])
  const chatStreamCallbacksRef = useRef<Array<(update: ChatStreamUpdate) => void>>([])
  const chatErrorCallbacksRef = useRef<Array<(error: string) => void>>([])

  const handleStreamEvent = useCallback((event: string, data: unknown): void => {
    switch (event) {
      case "message":
        if (isMessageData(data)) {
          setTaskStatus(TaskStatus.RUNNING)
          invokeAll(chatMessageCallbacksRef.current, data.message)
        }
        break

      case "message_start":
        setTaskStatus(TaskStatus.RUNNING)
        invokeAll(chatStreamCallbacksRef.current, { type: "start" })
        break

      case "message_chunk":
        if (isMessageData(data)) {
          invokeAll(chatStreamCallbacksRef.current, { type: "chunk", text: data.message })
        }
        break

      case "message_end":
        invokeAll(chatStreamCallbacksRef.current, { type: "end" })
        break

      case "error":
        if (isMessageData(data)) {
          invokeAll(chatErrorCallbacksRef.current, data.message)
        }
        break

      case "done":
        break

      default:
        console.warn("Unknown chat stream event:", event)
    }
  }, [])

  const sendChatMessage = useCallback(
    async (thesisId: string, conversationId: string, message: string): Promise<void> => {
      if (token == null || token === "") {
        throw new Error("Not authenticated")
      }

      setTaskStatus(TaskStatus.PENDING)

      try {
        await streamChat({
          url: createApiEndpoint("agent", "chat"),
          token,
          body: {
            message,
            conversation_id: conversationId,
            thesis_id: thesisId,
          },
          onEvent: ({ event, data }) => {
            handleStreamEvent(event, data)
          },
        })
        setTaskStatus(TaskStatus.COMPLETED)
      } catch (error) {
        setTaskStatus(TaskStatus.FAILED)
        throw error
      }
    },
    [token, handleStreamEvent]
  )

  const onChatMessage = useCallback((callback: (message: string) => void) => {
    chatMessageCallbacksRef.current.push(callback)
    return () => {
      const index = chatMessageCallbacksRef.current.indexOf(callback)
      if (index > -1) chatMessageCallbacksRef.current.splice(index, 1)
    }
  }, [])

  const onChatStream = useCallback((callback: (update: ChatStreamUpdate) => void) => {
    chatStreamCallbacksRef.current.push(callback)
    return () => {
      const index = chatStreamCallbacksRef.current.indexOf(callback)
      if (index > -1) chatStreamCallbacksRef.current.splice(index, 1)
    }
  }, [])

  const onChatError = useCallback((callback: (error: string) => void) => {
    chatErrorCallbacksRef.current.push(callback)
    return () => {
      const index = chatErrorCallbacksRef.current.indexOf(callback)
      if (index > -1) chatErrorCallbacksRef.current.splice(index, 1)
    }
  }, [])

  const contextValue = useMemo<ChatContextValue>(
    () => ({
      taskStatus,
      canSendMessage:
        taskStatus === null ||
        taskStatus === TaskStatus.COMPLETED ||
        taskStatus === TaskStatus.FAILED,
      sendChatMessage,
      onChatMessage,
      onChatStream,
      onChatError,
    }),
    [taskStatus, sendChatMessage, onChatMessage, onChatStream, onChatError]
  )

  return <ChatContext.Provider value={contextValue}>{children}</ChatContext.Provider>
}

/**
 * Hook to access the chat context provided by `ChatProvider`.
 */
export function useChat(): ChatContextValue {
  const context = useContext(ChatContext)
  if (context === null) {
    throw new Error("useChat must be used within a ChatProvider")
  }
  return context
}
