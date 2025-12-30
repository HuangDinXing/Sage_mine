/**
 * Unified WebSocket Context for Thesis Editor
 * 統一管理 thesis 相關的 WebSocket 連接
 */

"use client"

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react"

import { WebSocketRPCClient } from "@/lib/websocket/rpc-client"
import type { ChatWebSocketResponse } from "@/lib/websocket/types"
import { TaskStatus, WebSocketConnectionState } from "@/lib/websocket/types"
import { useAuthStore } from "@/store/auth-store"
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
    thesisId: string,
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

  // Optional debug info (opt-in)
  debug?: {
    connectCallCount: number
  }
}

const WebSocketContext = createContext<WebSocketContextValue | null>(null)

interface WebSocketProviderProps {
  children: React.ReactNode
  enabled?: boolean
  /** When true, expose lightweight debug info (e.g. connect call count) */
  debug?: boolean
}

const getWebSocketUrl = (token: string | null): string => {
  if (typeof window === "undefined") {
    return ""
  }

  // Use NEXT_PUBLIC_API_URL from environment variables (Next.js convention)
  const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api"

  // Convert HTTP(S) URL to WebSocket URL
  let baseUrl = ""
  try {
    const url = new URL(apiUrl)
    const wsProtocol = url.protocol === "https:" ? "wss:" : "ws:"
    baseUrl = `${wsProtocol}//${url.host}/api/agent/`
  } catch (error) {
    console.error("Invalid NEXT_PUBLIC_API_URL:", apiUrl, error)
    // Fallback to localhost
    baseUrl = "ws://localhost:8000/api/agent/"
  }

  // Append token to URL if available (only when it's a non-empty string)
  if (typeof token === "string" && token.length > 0) {
    try {
      const urlObj = new URL(baseUrl)
      urlObj.searchParams.set("token", token)
      baseUrl = urlObj.toString()
    } catch {
      // Fallback to manual append if URL constructor fails for some reason
      baseUrl += `?token=${encodeURIComponent(String(token))}`
    }
  }

  return baseUrl
}

// Browser-friendly alias for timer IDs returned by setInterval/setTimeout
type TimerId = ReturnType<typeof setInterval>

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

// Runtime type guard for ChatWebSocketResponse (make sendChatMessage safe)
const isChatWebSocketResponse = (value: unknown): value is ChatWebSocketResponse => {
  if (value === null || typeof value !== "object") return false
  const v = value as { answer?: unknown; timestamp?: unknown; conversation?: unknown }
  if (typeof v.answer !== "string" || typeof v.timestamp !== "number") return false
  if (v.conversation === null || typeof v.conversation !== "object") return false
  const conv = v.conversation as { id?: unknown; thesis_id?: unknown }
  return typeof conv.id === "string" && typeof conv.thesis_id === "string"
}

/**
 * Poll the agent task status periodically and expose helpers to start/reset polling.
 * - `clientRef` should point to a connected `WebSocketRPCClient` instance
 * - `mountedRef` ensures state updates only happen while the component is mounted
 */
export function useTaskStatusPolling({
  clientRef,
  mountedRef,
}: {
  clientRef: React.MutableRefObject<WebSocketRPCClient | null>
  mountedRef: React.MutableRefObject<boolean>
}) {
  const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null)
  const pollIntervalRef = useRef<TimerId | null>(null)

  const resetTaskStatus = useCallback(() => {
    setTaskStatus(null)
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
  }, [])

  const handleTaskStatusResult = useCallback(
    (result: unknown): void => {
      if (isTaskStatus(result) && mountedRef.current) {
        setTaskStatus(result)
        if (result === TaskStatus.COMPLETED || result === TaskStatus.FAILED) {
          resetTaskStatus()
        }
      }
    },
    [resetTaskStatus, mountedRef]
  )

  const handlePollingError = useCallback((error: unknown): void => {
    console.error("Failed to poll task status:", error)
    if (pollIntervalRef.current !== null) {
      clearInterval(pollIntervalRef.current)
      pollIntervalRef.current = null
    }
  }, [])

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
  }, [handleTaskStatusResult, handlePollingError, clientRef])

  const startPollingTaskStatus = useCallback(() => {
    if (pollIntervalRef.current !== null) {
      return
    }

    pollTaskStatus()
    const POLL_INTERVAL_MS = 1000
    pollIntervalRef.current = setInterval(pollTaskStatus, POLL_INTERVAL_MS)
  }, [pollTaskStatus])

  useEffect(
    () => () => {
      if (pollIntervalRef.current !== null) {
        clearInterval(pollIntervalRef.current)
        pollIntervalRef.current = null
      }
    },
    []
  )

  return { taskStatus, startPollingTaskStatus, resetTaskStatus }
}

/**
 * Helper hook to initialize and manage the WebSocket client lifecycle.
 * Kept outside the provider to keep the provider concise and testable.
 */
function useInitializeWebSocketClient({
  clientRef,
  mountedRef,
  enabled,
  hasHydrated,
  token,
  handleNotification,
  setConnectionState,
  debug = false,
}: {
  clientRef: React.MutableRefObject<WebSocketRPCClient | null>
  mountedRef: React.MutableRefObject<boolean>
  enabled: boolean
  hasHydrated: boolean
  token: string | null
  handleNotification: (method: string, params: unknown) => void
  setConnectionState: (state: WebSocketConnectionState) => void
  debug?: boolean
}) {
  // Effect: create or destroy client based on token/enable/hydration
  useEffect(() => {
    if (!enabled || !hasHydrated || token == null) {
      if (clientRef.current !== null) {
        clientRef.current.disconnect()
        clientRef.current = null
      }

      return
    }

    const wsUrl = getWebSocketUrl(token)
    if (wsUrl === "") {
      console.error("Unable to determine WebSocket URL")
      return
    }

    clientRef.current = new WebSocketRPCClient({
      url: wsUrl,
      reconnectInterval: 3000,
      maxReconnectAttempts: 5,
      timeout: 600000, // 10 minutes for long AI processing
      debug,
    })

    const unsubscribeStateChange = clientRef.current.onStateChange(state => {
      if (mountedRef.current) {
        setConnectionState(state)
      }
    })

    const unsubscribeNotification = clientRef.current.onNotification(handleNotification)

    clientRef.current.connect().catch(error => {
      console.error("[WebSocket Effect] connect() failed:", error)
    })

    return () => {
      unsubscribeStateChange()
      unsubscribeNotification()
      if (clientRef.current !== null) {
        clientRef.current.disconnect()
        clientRef.current = null
      }
    }
  }, [
    enabled,
    hasHydrated,
    token,
    handleNotification,
    setConnectionState,
    mountedRef,
    debug,
    clientRef,
  ])

  // Effect: ensure auto-reconnect attempt when connection becomes DISCONNECTED
  useEffect(() => {
    if (clientRef.current !== null && enabled && clientRef.current.isDisconnected) {
      clientRef.current.connect().catch(error => {
        console.error("Auto-connect failed:", error)
      })
    }
  }, [enabled, clientRef])
}

/**
 * WebSocketProvider exposes a unified WebSocket context for thesis editor features.
 * Keep the provider thin and readable — heavy lifting is delegated to helper hooks.
 */
export const WebSocketProvider = (props: WebSocketProviderProps) => (
  <WebSocketProviderInner {...props} />
)

function WebSocketProviderInner({
  children,
  enabled = true,
  debug = false,
}: WebSocketProviderProps) {
  const [connectionState, setConnectionState] = useState<WebSocketConnectionState>(
    WebSocketConnectionState.DISCONNECTED
  )
  const token = useAuthStore(state => state.token)
  const hasHydrated = useAuthStore(state => state._hasHydrated)
  const clientRef = useRef<WebSocketRPCClient | null>(null)
  const mountedRef = useRef(true)

  // Callback refs
  const chatMessageCallbacksRef = useRef<Array<(message: string) => void>>([])
  const chatErrorCallbacksRef = useRef<Array<(error: string) => void>>([])
  const operationsCallbacksRef = useRef<Array<(operations: ContentModification[]) => void>>([])
  const operationsErrorCallbacksRef = useRef<Array<(error: string) => void>>([])

  // Use the top-level `useTaskStatusPolling` hook (defined above)
  // This prevents duplicate implementations and keeps the provider small.

  const { taskStatus, startPollingTaskStatus, resetTaskStatus } = useTaskStatusPolling({
    clientRef,
    mountedRef,
  })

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

  // Initialize WebSocket client + auto-connect logic extracted to custom hook
  useInitializeWebSocketClient({
    clientRef,
    mountedRef,
    enabled,
    hasHydrated,
    token,
    handleNotification,
    setConnectionState,
    debug,
  })

  // Cleanup on unmount (kept here since it concerns polling/mounted refs)
  useEffect(
    () => () => {
      mountedRef.current = false
      // Ask the polling hook to stop (it manages its own interval)
      resetTaskStatus()
    },
    [resetTaskStatus]
  )

  // Initialization logic is handled by the top-level `useInitializeWebSocketClient` helper
  // (defined above) so we don't duplicate code here.
  // Connection methods
  const { connect, disconnect } = useMemo(
    () => ({
      connect: async () => {
        if (clientRef.current !== null) {
          await clientRef.current.connect()
        }
      },
      disconnect: () => {
        if (clientRef.current !== null) {
          clientRef.current.disconnect()
        }
      },
    }),
    [clientRef]
  )

  // Chat methods
  const sendChatMessage = useCallback(
    async (
      thesisId: string,
      conversationId: string,
      message: string
    ): Promise<ChatWebSocketResponse | null> => {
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

        if (isChatWebSocketResponse(result)) {
          return result
        }

        console.warn("Unexpected chat response shape:", result)
        return null
      } catch (error) {
        console.error("Failed to send chat message:", error)
        throw error
      }
    },
    [startPollingTaskStatus]
  )

  const { onChatMessage, onChatError, onOperations, onOperationsError } = useMemo(() => {
    const makeRegistrar =
      <T,>(ref: React.MutableRefObject<Array<(arg: T) => void>>) =>
      (callback: (arg: T) => void) => {
        ref.current.push(callback)
        return () => {
          const index = ref.current.indexOf(callback)
          if (index > -1) ref.current.splice(index, 1)
        }
      }

    return {
      onChatMessage: makeRegistrar<string>(chatMessageCallbacksRef),
      onChatError: makeRegistrar<string>(chatErrorCallbacksRef),
      onOperations: makeRegistrar<ContentModification[]>(operationsCallbacksRef),
      onOperationsError: makeRegistrar<string>(operationsErrorCallbacksRef),
    }
  }, [
    chatMessageCallbacksRef,
    chatErrorCallbacksRef,
    operationsCallbacksRef,
    operationsErrorCallbacksRef,
  ])

  const contextValue = useMemo<WebSocketContextValue>(() => {
    const base: WebSocketContextValue = {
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

    if (debug) {
      return {
        ...base,
        debug: {
          connectCallCount: clientRef.current?.connectCallCount ?? 0,
        },
      }
    }

    return base
  }, [
    connectionState,
    taskStatus,
    connect,
    disconnect,
    sendChatMessage,
    onChatMessage,
    onChatError,
    onOperations,
    onOperationsError,
    debug,
    clientRef,
  ])

  return <WebSocketContext.Provider value={contextValue}>{children}</WebSocketContext.Provider>
}

/**
 * Hook to access the WebSocket context provided by `WebSocketProvider`.
 */
export function useWebSocket(): WebSocketContextValue {
  const context = useContext(WebSocketContext)
  if (context === null) {
    throw new Error("useWebSocket must be used within a WebSocketProvider")
  }
  return context
}
