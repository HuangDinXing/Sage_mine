import { useAuthStore } from "@/store/auth-store"
import type { ApiResponse } from "@/types/api"

export const API_CONFIG = {
  baseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api",
} as const

export const HTTP_STATUS = {
  OK: 200,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  INTERNAL_SERVER_ERROR: 500,
  SERVICE_UNAVAILABLE: 503,
} as const

export class APIError extends Error {
  constructor(
    public message: string,
    public status: number = 500,
    public code?: string
  ) {
    super(message)
    this.name = "APIError"
  }
}

interface RequestOptions<T = unknown> {
  method?: string
  data?: T
  token?: string
  headers?: Record<string, string>
}

export interface ApiRequestOptions<Response, Body> extends RequestOptions<Body> {
  onSuccess?: (result: ApiResponse<Response>) => Promise<void> | void
}

const isNetworkError = (error: unknown): boolean =>
  typeof error === "object" && error !== null && "code" in error && error.code === "ECONNREFUSED"

const joinUrl = (...paths: (string | undefined | null)[]): string => {
  const validPaths = paths.filter(
    (path): path is string => typeof path === "string" && path.length > 0
  )

  if (validPaths.length === 0) {
    return ""
  }

  // Preserve leading "/" so relative API bases like "/api" stay same-origin
  // when served behind Nginx/ngrok (absolute URL joining would strip it).
  const preserveLeadingSlash = validPaths[0].startsWith("/")

  const joined = validPaths
    .map((path) => path.replace(/^\/+|\/+$/gu, ""))
    .filter((path) => path.length > 0)
    .join("/")

  return preserveLeadingSlash ? `/${joined}` : joined
}

export const createApiEndpoint = (...paths: (string | undefined | null)[]): string => {
  const url = joinUrl(API_CONFIG.baseUrl, ...paths)
  // 確保 URL 結尾有斜線，避免 FastAPI 重定向
  return url.endsWith("/") ? url : `${url}/`
}

export const buildFetchOptions = <Response, Body>(
  options: ApiRequestOptions<Response, Body>
): RequestInit => {
  const { method = "POST", token, headers = {}, data } = options

  const requestHeaders: Record<string, string> = {
    ...headers,
  }

  if (!(data instanceof FormData)) {
    requestHeaders["Content-Type"] = "application/json"
  }

  if (token != null && token.trim() !== "") {
    requestHeaders.Authorization = `Bearer ${token}`
  }

  const fetchOptions: RequestInit = {
    method,
    headers: requestHeaders,
  }

  if (data != null) {
    fetchOptions.body = data instanceof FormData ? data : JSON.stringify(data)
  }

  return fetchOptions
}

export const handleApiResponse = async <T>(
  response: Response,
  onSuccess?: (result: ApiResponse<T>) => Promise<void> | void
): Promise<ApiResponse<T>> => {
  const jsonResponse: unknown = await response.json()

  if (!isApiResponse<T>(jsonResponse)) {
    throw new APIError("Invalid API response format", response.status)
  }

  const result = jsonResponse

  if (!response.ok) {
    const errorMessage =
      result.message != null && result.message.trim() !== "" ? result.message : "API request failed"
    throw new APIError(errorMessage, response.status)
  }

  if (onSuccess != null) {
    await onSuccess(result)
  }

  return result
}

export const handleApiError = (error: unknown): APIError => {
  if (error instanceof APIError) {
    return error
  }

  if (isNetworkError(error)) {
    return new APIError("Service unavailable", HTTP_STATUS.SERVICE_UNAVAILABLE)
  }

  return new APIError("Network error occurred", HTTP_STATUS.INTERNAL_SERVER_ERROR)
}

const isApiResponse = <T>(obj: unknown): obj is ApiResponse<T> =>
  typeof obj === "object" && obj !== null && "data" in obj

// 統一處理 401:清除認證狀態並導向登入頁。
// 不在元件外呼叫 React hooks(如 useRouter);改派發全域事件讓 client 元件以
// SPA 方式導航,並以整頁 redirect 作為安全後備。
export const handleUnauthorized = async (): Promise<void> => {
  const { clearAuth } = useAuthStore.getState()
  clearAuth()

  if (typeof window !== "undefined") {
    try {
      window.dispatchEvent(new CustomEvent("unauthorized"))
    } catch {
      // ignore if CustomEvent isn't supported
    }

    // Use replace to avoid polluting browser history.
    window.location.replace("/login")
  }
}
