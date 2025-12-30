/**
 * WebSocket JSON-RPC 2.0 Types
 */

export interface JSONRPCRequest {
  jsonrpc: "2.0"
  method: string
  params?: Record<string, unknown> | unknown[]
  id?: string | number | null
}

export interface JSONRPCResponse {
  jsonrpc: "2.0"
  result?: unknown
  error?: JSONRPCError
  id?: string | number | null
}

export interface JSONRPCError {
  code: number
  message: string
  data?: unknown
}

export interface WebSocketRPCError extends Error {
  code?: number
  data?: unknown
}

export enum WebSocketConnectionState {
  CONNECTING = "connecting",
  CONNECTED = "connected",
  DISCONNECTED = "disconnected",
  RECONNECTING = "reconnecting",
  ERROR = "error",
}

export interface ChatWebSocketRequest {
  message: string
  conversation_id: string
  thesis_id: string
}

export interface ChatWebSocketResponse {
  answer: string
  conversation: {
    id: string
    name: string
    thesis_id: string
    created_at?: string
    updated_at?: string
  }
  timestamp: number
  client_id?: string
}

export interface WebSocketConfig {
  url: string
  reconnectInterval?: number
  maxReconnectAttempts?: number
  timeout?: number
}

export enum TaskStatus {
  PENDING = "pending",
  RUNNING = "running",
  COMPLETED = "completed",
  FAILED = "failed",
}

export interface TaskInfo {
  status: TaskStatus
  created_at: number
  started_at?: number
  completed_at?: number
}
