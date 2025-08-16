"use client"

import { useCallback, useEffect, useRef, useState } from "react"

import { WebSocketRPCClient } from "@/lib/websocket/rpc-client"
import type { ChatWebSocketResponse } from "@/lib/websocket/types"
import { TaskStatus, WebSocketConnectionState } from "@/lib/websocket/types"

interface UseWebSocketChatOptions {
  thesisId: string
  enabled?: boolean
}

interface UseWebSocketChatReturn {
  connectionState: WebSocketConnectionState
  isConnected: boolean
  isConnecting: boolean
  isDisconnected: boolean
  taskStatus: TaskStatus | null
  canSendMessage: boolean
  sendMessage: (conversationId: string, message: string) => Promise<ChatWebSocketResponse | null>
  connect: () => Promise<void>
  disconnect: () => void
  onMessage: (callback: (message: string) => void) => () => void
  onError: (callback: (error: string) => void) => () => void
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

// Type guard for TaskStatus
const isTaskStatus = (value: unknown): value is TaskStatus =>
  typeof value === "string" && (Object.values(TaskStatus) as string[]).includes(value)

// Type guard for WebSocket notification params
const isMessageParams = (params: unknown): params is { message: string } =>
  params !== null &&
  typeof params === "object" &&
  "message" in params &&
  typeof (params as { message: unknown }).message === "string"

interface NotificationHandlerParams {
  method: string
  params: unknown
  messageCallbacks: Array<(message: string) => void>
  errorCallbacks: Array<(error: string) => void>
  resetTaskStatus: () => void
}

const handleNotification = ({
  method,
  params,
  messageCallbacks,
  errorCallbacks,
}: NotificationHandlerParams): void => {
  if (method === "message" && isMessageParams(params)) {
    const { message } = params
    messageCallbacks.forEach(callback => {
      try {
        callback(message)
      } catch (error) {
        console.error("Error in message callback:", error)
      }
    })
  } else if (method === "error" && isMessageParams(params)) {
    const { message: errorMessage } = params
    errorCallbacks.forEach(callback => {
      try {
        callback(errorMessage)
      } catch (error) {
        console.error("Error in error callback:", error)
      }
    })
  }
}

export function useWebSocketChat({
  thesisId,
  enabled = true,
}: UseWebSocketChatOptions): UseWebSocketChatReturn {
  const [connectionState, setConnectionState] = useState<WebSocketConnectionState>(
    WebSocketConnectionState.DISCONNECTED
  )
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null)

  const clientRef = useRef<WebSocketRPCClient | null>(null)
  const mountedRef = useRef(true)
  const messageCallbacksRef = useRef<Array<(message: string) => void>>([])
  const errorCallbacksRef = useRef<Array<(error: string) => void>>([])
  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null)

  // Reset task status function
  const resetTaskStatus = useCallback(() => {
    setTaskStatus(null)
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
  }, [])

  // Initialize WebSocket client
  useEffect(() => {
    if (!enabled || thesisId === "") {
      return
    }

    const wsUrl = getWebSocketUrl()
    if (wsUrl === "") {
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

    // Handle notifications from backend
    const unsubscribeNotification = clientRef.current.onNotification((method, params) => {
      if (!mountedRef.current) return

      handleNotification({
        method,
        params,
        messageCallbacks: messageCallbacksRef.current,
        errorCallbacks: errorCallbacksRef.current,
        resetTaskStatus,
      })
    })

    return () => {
      unsubscribeStateChange()
      unsubscribeNotification()
      if (clientRef.current !== null) {
        clientRef.current.disconnect()
        clientRef.current = null
      }
    }
  }, [thesisId, enabled, resetTaskStatus])

  // Auto-connect when client is ready
  useEffect(() => {
    if (
      clientRef.current !== null &&
      enabled &&
      connectionState === WebSocketConnectionState.DISCONNECTED
    ) {
      clientRef.current.connect().catch(error => {
        console.error("Failed to connect WebSocket:", error)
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

  // Handle task status result
  const handleTaskStatusResult = useCallback((result: unknown): void => {
    if (isTaskStatus(result) && mountedRef.current) {
      setTaskStatus(result)

      // Stop polling when task is completed or failed
      if (
        (result === TaskStatus.COMPLETED || result === TaskStatus.FAILED) &&
        pollIntervalRef.current !== null
      ) {
        clearInterval(pollIntervalRef.current)
        pollIntervalRef.current = null
      }
    }
  }, [])

  // Handle polling error
  const handlePollingError = useCallback((error: unknown): void => {
    console.error("Failed to poll task status:", error)
    // Stop polling on error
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
      clearInterval(pollIntervalRef.current)
    }

    // Initial poll
    pollTaskStatus()

    // Poll every second
    const POLL_INTERVAL_MS = 1000
    pollIntervalRef.current = setInterval(pollTaskStatus, POLL_INTERVAL_MS)
  }, [pollTaskStatus])

  const connect = useCallback(async () => {
    if (clientRef.current !== null) {
      try {
        await clientRef.current.connect()
      } catch (error) {
        console.error("Failed to connect WebSocket:", error)
        throw error
      }
    }
  }, [])

  const disconnect = useCallback(() => {
    if (clientRef.current !== null) {
      clientRef.current.disconnect()
    }
  }, [])

  const sendMessage = useCallback(
    async (conversationId: string, message: string): Promise<ChatWebSocketResponse | null> => {
      if (!(clientRef.current?.isConnected ?? false) || clientRef.current == null) {
        throw new Error("WebSocket is not connected")
      }

      try {
        const params: Record<string, unknown> = {
          message,
          conversation_id: conversationId,
          thesis_id: thesisId,
        }

        await clientRef.current.call("agent.chat", params)

        // Start polling task status after sending message
        startPollingTaskStatus()

        return null
      } catch (error) {
        console.error("Failed to send message:", error)
        throw error
      }
    },
    [thesisId, startPollingTaskStatus]
  )

  const onMessage = useCallback((callback: (message: string) => void): (() => void) => {
    messageCallbacksRef.current.push(callback)
    return () => {
      const index = messageCallbacksRef.current.indexOf(callback)
      if (index > -1) {
        messageCallbacksRef.current.splice(index, 1)
      }
    }
  }, [])

  const onError = useCallback((callback: (error: string) => void): (() => void) => {
    errorCallbacksRef.current.push(callback)
    return () => {
      const index = errorCallbacksRef.current.indexOf(callback)
      if (index > -1) {
        errorCallbacksRef.current.splice(index, 1)
      }
    }
  }, [])

  return {
    connectionState,
    isConnected: connectionState === WebSocketConnectionState.CONNECTED,
    isConnecting:
      connectionState === WebSocketConnectionState.CONNECTING ||
      connectionState === WebSocketConnectionState.RECONNECTING,
    isDisconnected:
      connectionState === WebSocketConnectionState.DISCONNECTED ||
      connectionState === WebSocketConnectionState.ERROR,
    taskStatus,
    canSendMessage:
      connectionState === WebSocketConnectionState.CONNECTED &&
      (taskStatus === null || taskStatus === TaskStatus.COMPLETED),
    sendMessage,
    connect,
    disconnect,
    onMessage,
    onError,
  }
}
