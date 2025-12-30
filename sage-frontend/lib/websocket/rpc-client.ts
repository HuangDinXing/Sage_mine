/**
 * WebSocket JSON-RPC 2.0 Client
 */

import { WebSocketConnectionState } from "./types"

import type { JSONRPCRequest, JSONRPCResponse, WebSocketConfig, WebSocketRPCError } from "./types"

const DEFAULT_RECONNECT_INTERVAL = 3000
const DEFAULT_MAX_RECONNECT_ATTEMPTS = 5
const DEFAULT_TIMEOUT = 600000 // 10 minutes for long AI processing
const MANUAL_CLOSE_CODE = 1000

export class WebSocketRPCClient {
  private ws: WebSocket | null = null
  private readonly url: string
  private readonly reconnectInterval: number
  private readonly maxReconnectAttempts: number
  private readonly timeout: number
  private currentReconnectAttempts = 0
  private reconnectTimer: NodeJS.Timeout | null = null

  // Lightweight diagnostics (only used when `debug` is enabled in config)
  private readonly debug: boolean = false
  private connectCallCountInternal = 0

  public get connectCallCount(): number {
    return this.connectCallCountInternal
  }

  private readonly pendingRequests = new Map<
    string | number,
    {
      resolve: (value: unknown) => void
      reject: (error: WebSocketRPCError) => void
      timeout: NodeJS.Timeout
    }
  >()

  private readonly onStateChangeListeners: Array<(state: WebSocketConnectionState) => void> = []
  private readonly onNotificationListeners: Array<(method: string, params: unknown) => void> = []

  public state: WebSocketConnectionState = WebSocketConnectionState.DISCONNECTED

  constructor(config: WebSocketConfig & { debug?: boolean }) {
    this.url = config.url
    this.reconnectInterval = config.reconnectInterval ?? DEFAULT_RECONNECT_INTERVAL
    this.maxReconnectAttempts = config.maxReconnectAttempts ?? DEFAULT_MAX_RECONNECT_ATTEMPTS
    this.timeout = config.timeout ?? DEFAULT_TIMEOUT
    this.debug = Boolean(config.debug === true)
  }

  public async connect(): Promise<void> {
    // Track connect calls (lightweight diagnostic)
    this.connectCallCountInternal++
    if (this.debug) {
      console.debug(`[WebSocketRPCClient] connect() called (${this.connectCallCountInternal})`)
    }

    // If there's an existing open OR connecting socket, don't create another one
    if (this.ws?.readyState === WebSocket.OPEN || this.ws?.readyState === WebSocket.CONNECTING) {
      return
    }

    this.setState(WebSocketConnectionState.CONNECTING)

    await new Promise<void>((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url)

        this.ws.onopen = () => {
          this.setState(WebSocketConnectionState.CONNECTED)
          this.currentReconnectAttempts = 0
          resolve()
        }

        this.ws.onmessage = event => {
          try {
            const data: unknown = JSON.parse(event.data)
            this.handleMessage(data)
          } catch (error) {
            console.error("Failed to parse WebSocket message:", error)
          }
        }

        this.ws.onclose = event => {
          this.setState(WebSocketConnectionState.DISCONNECTED)
          this.rejectAllPendingRequests(new Error("Connection closed"))

          if (!event.wasClean && this.currentReconnectAttempts < this.maxReconnectAttempts) {
            this.scheduleReconnect()
          }
        }

        this.ws.onerror = () => {
          this.setState(WebSocketConnectionState.ERROR)
          reject(new Error("WebSocket connection failed"))
        }
      } catch (error) {
        this.setState(WebSocketConnectionState.ERROR)
        reject(error instanceof Error ? error : new Error("Unknown error"))
      }
    })
  }

  public disconnect(): void {
    this.clearReconnectTimer()

    if (this.ws !== null) {
      this.ws.close(MANUAL_CLOSE_CODE, "Manual disconnect")
      this.ws = null
    }

    this.setState(WebSocketConnectionState.DISCONNECTED)
    this.rejectAllPendingRequests(new Error("Connection manually closed"))
  }

  public async call(method: string, params?: Record<string, unknown>): Promise<unknown> {
    if (this.state !== WebSocketConnectionState.CONNECTED) {
      throw new Error("WebSocket is not connected")
    }

    const id = this.generateRequestId()
    const request: JSONRPCRequest = {
      jsonrpc: "2.0",
      method,
      params,
      id,
    }

    return await new Promise<unknown>((resolve, reject) => {
      const timeout = setTimeout(() => {
        this.pendingRequests.delete(id)
        reject(new Error(`Request timeout: ${method}`))
      }, this.timeout)

      this.pendingRequests.set(id, {
        resolve,
        reject: (error: WebSocketRPCError) => reject(error),
        timeout,
      })

      try {
        this.ws?.send(JSON.stringify(request))
      } catch (error) {
        this.pendingRequests.delete(id)
        clearTimeout(timeout)
        reject(error)
      }
    })
  }

  public onStateChange(listener: (state: WebSocketConnectionState) => void): () => void {
    this.onStateChangeListeners.push(listener)
    return () => {
      const index = this.onStateChangeListeners.indexOf(listener)
      if (index > -1) {
        this.onStateChangeListeners.splice(index, 1)
      }
    }
  }

  public onNotification(listener: (method: string, params: unknown) => void): () => void {
    this.onNotificationListeners.push(listener)
    return () => {
      const index = this.onNotificationListeners.indexOf(listener)
      if (index > -1) {
        this.onNotificationListeners.splice(index, 1)
      }
    }
  }

  private setState(newState: WebSocketConnectionState): void {
    if (this.state !== newState) {
      this.state = newState
      this.onStateChangeListeners.forEach(listener => listener(newState))
    }
  }

  private handleMessage(data: unknown): void {
    // Handle JSON-RPC response (has id)
    if (this.isJSONRPCResponse(data)) {
      if (data.id !== undefined && data.id !== null) {
        const pending = this.pendingRequests.get(data.id)
        if (pending !== undefined) {
          clearTimeout(pending.timeout)
          this.pendingRequests.delete(data.id)

          if (data.error !== undefined) {
            const error = new Error(data.error.message) as WebSocketRPCError
            error.code = data.error.code
            error.data = data.error.data
            pending.reject(error)
          } else {
            pending.resolve(data.result)
          }
        }
      }
    }
    // Handle JSON-RPC notification (no id)
    else if (this.isJSONRPCNotification(data)) {
      this.onNotificationListeners.forEach(listener => {
        try {
          listener(data.method, data.params)
        } catch (error) {
          console.error("Error in notification listener:", error)
        }
      })
    }
  }

  private isJSONRPCResponse(data: unknown): data is JSONRPCResponse {
    return (
      typeof data === "object" &&
      data !== null &&
      "jsonrpc" in data &&
      ("result" in data || "error" in data) &&
      "id" in data
    )
  }

  private isJSONRPCNotification(data: unknown): data is JSONRPCRequest {
    return (
      typeof data === "object" &&
      data !== null &&
      "jsonrpc" in data &&
      "method" in data &&
      (!("id" in data) || (data as { id: unknown }).id === null)
    )
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer !== null) {
      return
    }

    this.setState(WebSocketConnectionState.RECONNECTING)
    this.currentReconnectAttempts++

    this.reconnectTimer = setTimeout(async () => {
      this.reconnectTimer = null

      try {
        await this.connect()
      } catch (error) {
        console.error(`Reconnect attempt ${this.currentReconnectAttempts} failed:`, error)

        if (this.currentReconnectAttempts < this.maxReconnectAttempts) {
          this.scheduleReconnect()
        } else {
          this.setState(WebSocketConnectionState.ERROR)
        }
      }
    }, this.reconnectInterval)
  }

  private clearReconnectTimer(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
  }

  private rejectAllPendingRequests(error: Error): void {
    this.pendingRequests.forEach(({ reject, timeout }) => {
      clearTimeout(timeout)
      reject(error as WebSocketRPCError)
    })
    this.pendingRequests.clear()
  }

  private generateRequestId(): string {
    return `req_${Date.now()}_${Math.random().toString().substr(2)}`
  }

  public get isConnected(): boolean {
    return this.state === WebSocketConnectionState.CONNECTED
  }

  public get isConnecting(): boolean {
    return (
      this.state === WebSocketConnectionState.CONNECTING ||
      this.state === WebSocketConnectionState.RECONNECTING
    )
  }

  public get isDisconnected(): boolean {
    return (
      this.state === WebSocketConnectionState.DISCONNECTED ||
      this.state === WebSocketConnectionState.ERROR
    )
  }
}
