/**
 * Unified WebSocket Context for Thesis Editor
 * 統一管理 thesis 相關的 WebSocket 連接
 */

"use client"

import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react"

import { WebSocketRPCClient } from "@/lib/websocket/rpc-client"
import type { ChatWebSocketResponse } from "@/lib/websocket/types"
import { TaskStatus, WebSocketConnectionState } from "@/lib/websocket/types"
import type { ContentModification } from "@/types/operations"

interface WebSocketContextValue {
  // Connection state
  connectionState: WebSocketConnectionState
  isConnected: boolean
  isConnecting: boolean
  isDisconnected: boolean

  // Connection methods
  connect: () => Promise<void>
  disconnect: () => void

  // Chat methods
  sendChatMessage: (
    conversationId: string,
    message: string
  ) => Promise<ChatWebSocketResponse | null>
  taskStatus: TaskStatus | null
  canSendMessage: boolean
  onChatMessage: (callback: (message: string) => void) => () => void
  onChatError: (callback: (error: string) => void) => () => void

  // Operations methods
  onOperations: (callback: (operations: ContentModification[]) => void) => () => void
  onOperationsError: (callback: (error: string) => void) => () => void
}

const WebSocketContext = createContext<WebSocketContextValue | null>(null)

interface WebSocketProviderProps {
  children: React.ReactNode
  thesisId: string
  enabled?: boolean
}

const getWebSocketUrl = (): string => {
  if (typeof window === "undefined") {
    return ""
  }

  const { protocol, host } = window.location

  // Default to localhost:8000 for development
  if (host.includes("localhost") || host.includes("127.0.0.1")) {
    return `${protocol === "https:" ? "wss:" : "ws:"}//localhost:8000/api/agent`
  }

  return `${protocol === "https:" ? "wss:" : "ws:"}//${host}/api/agent`
}

// Type guards
const isTaskStatus = (value: unknown): value is TaskStatus =>
  typeof value === "string" && (Object.values(TaskStatus) as string[]).includes(value)

const isMessageParams = (params: unknown): params is { message: string } =>
  params !== null &&
  typeof params === "object" &&
  "message" in params &&
  typeof (params as { message: unknown }).message === "string"

const isOperationsParams = (params: unknown): params is { operations: ContentModification[] } =>
  params !== null &&
  typeof params === "object" &&
  "operations" in params &&
  Array.isArray((params as { operations: unknown }).operations)

export function WebSocketProvider({ children, thesisId, enabled = true }: WebSocketProviderProps) {
  const [connectionState, setConnectionState] = useState<WebSocketConnectionState>(
    WebSocketConnectionState.DISCONNECTED
  )
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null)

  const clientRef = useRef<WebSocketRPCClient | null>(null)
  const mountedRef = useRef(true)
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null)

  // Callback refs
  const chatMessageCallbacksRef = useRef<Array<(message: string) => void>>([])
  const chatErrorCallbacksRef = useRef<Array<(error: string) => void>>([])
  const operationsCallbacksRef = useRef<Array<(operations: ContentModification[]) => void>>([])
  const operationsErrorCallbacksRef = useRef<Array<(error: string) => void>>([])

  // Reset task status function
  const resetTaskStatus = useCallback(() => {
    setTaskStatus(null)
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
  }, [])

  // Handle task status result
  const handleTaskStatusResult = useCallback(
    (result: unknown): void => {
      if (isTaskStatus(result) && mountedRef.current) {
        setTaskStatus(result)
        if (result === TaskStatus.COMPLETED || result === TaskStatus.FAILED) {
          resetTaskStatus()
        }
      }
    },
    [resetTaskStatus]
  )

  // Handle polling error
  const handlePollingError = useCallback((error: unknown): void => {
    console.error("Failed to poll task status:", error)
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
  }, [])

  // Poll task status function
  const pollTaskStatus = useCallback(async (): Promise<void> => {
    if (!(clientRef.current?.isConnected ?? false) || clientRef.current == null) {
      return
    }

    try {
      const result = await clientRef.current.call("agent.get_task_status")
      handleTaskStatusResult(result)
    } catch (error) {
      handlePollingError(error)
    }
  }, [handleTaskStatusResult, handlePollingError])

  // Start polling task status
  const startPollingTaskStatus = useCallback(() => {
    if (pollIntervalRef.current !== null) {
      return
    }

    pollTaskStatus()
    const POLL_INTERVAL_MS = 1000
    pollIntervalRef.current = setInterval(pollTaskStatus, POLL_INTERVAL_MS)
  }, [pollTaskStatus])

  // Handle WebSocket notifications
  const handleNotification = useCallback((method: string, params: unknown): void => {
    switch (method) {
      case "message":
        if (isMessageParams(params)) {
          const { message } = params
          chatMessageCallbacksRef.current.forEach(callback => {
            try {
              callback(message)
            } catch (error) {
              console.error("Error in chat message callback:", error)
            }
          })
        }
        break

      case "error":
        if (isMessageParams(params)) {
          const { message: errorMessage } = params
          // Broadcast to both chat and operations error callbacks
          chatErrorCallbacksRef.current.forEach(callback => {
            try {
              callback(errorMessage)
            } catch (error) {
              console.error("Error in chat error callback:", error)
            }
          })
          operationsErrorCallbacksRef.current.forEach(callback => {
            try {
              callback(errorMessage)
            } catch (error) {
              console.error("Error in operations error callback:", error)
            }
          })
        }
        break

      case "operations":
        if (isOperationsParams(params)) {
          const { operations } = params
          operationsCallbacksRef.current.forEach(callback => {
            try {
              callback(operations)
            } catch (error) {
              console.error("Error in operations callback:", error)
            }
          })
        }
        break

      default:
        console.warn("Unknown notification method:", method)
    }
  }, [])

  // Initialize WebSocket client
  useEffect(() => {
    if (!enabled || thesisId === "") {
      return
    }

    const wsUrl = getWebSocketUrl()
    if (wsUrl === "") {
      console.error("Unable to determine WebSocket URL")
      return
    }

    clientRef.current = new WebSocketRPCClient({
      url: wsUrl,
      reconnectInterval: 3000,
      maxReconnectAttempts: 5,
      timeout: 600000, // 10 minutes for long AI processing
    })

    const unsubscribeStateChange = clientRef.current.onStateChange(state => {
      if (mountedRef.current) {
        setConnectionState(state)
      }
    })

    const unsubscribeNotification = clientRef.current.onNotification(handleNotification)

    return () => {
      unsubscribeStateChange()
      unsubscribeNotification()
      if (clientRef.current !== null) {
        clientRef.current.disconnect()
        clientRef.current = null
      }
    }
  }, [thesisId, enabled, handleNotification])

  // Auto-connect when client is ready
  useEffect(() => {
    if (
      clientRef.current !== null &&
      enabled &&
      connectionState === WebSocketConnectionState.DISCONNECTED
    ) {
      clientRef.current.connect().catch(error => {
        console.error("Auto-connect failed:", error)
      })
    }
  }, [enabled, connectionState])

  // Cleanup on unmount
  useEffect(
    () => () => {
      mountedRef.current = false
      if (pollIntervalRef.current !== null) {
        clearInterval(pollIntervalRef.current)
        pollIntervalRef.current = null
      }
    },
    []
  )

  // Connection methods
  const connect = useCallback(async () => {
    if (clientRef.current !== null) {
      await clientRef.current.connect()
    }
  }, [])

  const disconnect = useCallback(() => {
    if (clientRef.current !== null) {
      clientRef.current.disconnect()
    }
  }, [])

  // Chat methods
  const sendChatMessage = useCallback(
    async (conversationId: string, message: string): Promise<ChatWebSocketResponse | null> => {
      if (!(clientRef.current?.isConnected ?? false) || clientRef.current == null) {
        throw new Error("WebSocket is not connected")
      }

      try {
        const result = await clientRef.current.call("agent.chat", {
          thesis_id: thesisId,
          conversation_id: conversationId,
          message,
        })

        startPollingTaskStatus()
        return result as ChatWebSocketResponse
      } catch (error) {
        console.error("Failed to send chat message:", error)
        throw error
      }
    },
    [thesisId, startPollingTaskStatus]
  )

  const onChatMessage = useCallback((callback: (message: string) => void): (() => void) => {
    chatMessageCallbacksRef.current.push(callback)
    return () => {
      const index = chatMessageCallbacksRef.current.indexOf(callback)
      if (index > -1) {
        chatMessageCallbacksRef.current.splice(index, 1)
      }
    }
  }, [])

  const onChatError = useCallback((callback: (error: string) => void): (() => void) => {
    chatErrorCallbacksRef.current.push(callback)
    return () => {
      const index = chatErrorCallbacksRef.current.indexOf(callback)
      if (index > -1) {
        chatErrorCallbacksRef.current.splice(index, 1)
      }
    }
  }, [])

  const onOperations = useCallback(
    (callback: (operations: ContentModification[]) => void): (() => void) => {
      operationsCallbacksRef.current.push(callback)
      return () => {
        const index = operationsCallbacksRef.current.indexOf(callback)
        if (index > -1) {
          operationsCallbacksRef.current.splice(index, 1)
        }
      }
    },
    []
  )

  const onOperationsError = useCallback((callback: (error: string) => void): (() => void) => {
    operationsErrorCallbacksRef.current.push(callback)
    return () => {
      const index = operationsErrorCallbacksRef.current.indexOf(callback)
      if (index > -1) {
        operationsErrorCallbacksRef.current.splice(index, 1)
      }
    }
  }, [])

  const contextValue: WebSocketContextValue = {
    // Connection state
    connectionState,
    isConnected: connectionState === WebSocketConnectionState.CONNECTED,
    isConnecting:
      connectionState === WebSocketConnectionState.CONNECTING ||
      connectionState === WebSocketConnectionState.RECONNECTING,
    isDisconnected:
      connectionState === WebSocketConnectionState.DISCONNECTED ||
      connectionState === WebSocketConnectionState.ERROR,

    // Connection methods
    connect,
    disconnect,

    // Chat methods
    sendChatMessage,
    taskStatus,
    canSendMessage:
      connectionState === WebSocketConnectionState.CONNECTED &&
      (taskStatus === null || taskStatus === TaskStatus.COMPLETED),
    onChatMessage,
    onChatError,

    // Operations methods
    onOperations,
    onOperationsError,
  }

  return <WebSocketContext.Provider value={contextValue}>{children}</WebSocketContext.Provider>
}

export function useWebSocket(): WebSocketContextValue {
  const context = useContext(WebSocketContext)
  if (context === null) {
    throw new Error("useWebSocket must be used within a WebSocketProvider")
  }
  return context
}
