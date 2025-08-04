"use client"

import { useCallback, useEffect, useRef, useState } from "react"

import { WebSocketRPCClient } from "@/lib/websocket/rpc-client"
import type { ChatWebSocketResponse } from "@/lib/websocket/types"
import { WebSocketConnectionState } from "@/lib/websocket/types"

interface UseWebSocketChatOptions {
  thesisId: string
  enabled?: boolean
}

interface UseWebSocketChatReturn {
  connectionState: WebSocketConnectionState
  isConnected: boolean
  isConnecting: boolean
  isDisconnected: boolean
  sendMessage: (conversationId: string, message: string) => Promise<ChatWebSocketResponse | null>
  connect: () => Promise<void>
  disconnect: () => void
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

export function useWebSocketChat({
  thesisId,
  enabled = true,
}: UseWebSocketChatOptions): UseWebSocketChatReturn {
  const [connectionState, setConnectionState] = useState<WebSocketConnectionState>(
    WebSocketConnectionState.DISCONNECTED
  )

  const clientRef = useRef<WebSocketRPCClient | null>(null)
  const mountedRef = useRef(true)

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

    const unsubscribe = clientRef.current.onStateChange(state => {
      if (mountedRef.current) {
        setConnectionState(state)
      }
    })

    return () => {
      unsubscribe()
      if (clientRef.current !== null) {
        clientRef.current.disconnect()
        clientRef.current = null
      }
    }
  }, [thesisId, enabled])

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
    },
    []
  )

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

        const result = await clientRef.current.call("agent.chat", params)

        // Type guard to validate the response
        if (
          typeof result === "object" &&
          result !== null &&
          "answer" in result &&
          "conversation" in result
        ) {
          const response = result as {
            answer: string
            conversation: unknown
            timestamp?: number
            client_id?: string
          }
          return response as ChatWebSocketResponse
        }

        return null
      } catch (error) {
        console.error("Failed to send message:", error)
        return null
      }
    },
    [thesisId]
  )

  return {
    connectionState,
    isConnected: connectionState === WebSocketConnectionState.CONNECTED,
    isConnecting:
      connectionState === WebSocketConnectionState.CONNECTING ||
      connectionState === WebSocketConnectionState.RECONNECTING,
    isDisconnected:
      connectionState === WebSocketConnectionState.DISCONNECTED ||
      connectionState === WebSocketConnectionState.ERROR,
    sendMessage,
    connect,
    disconnect,
  }
}
