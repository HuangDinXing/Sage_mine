import type { ApiResponse } from "../../types/api"

const SECONDS_PER_MINUTE = 60
const MINUTES_PER_HOUR = 60
const HOURS_PER_DAY = 24
const DAYS_PER_WEEK = 7
const SECONDS_PER_WEEK = SECONDS_PER_MINUTE * MINUTES_PER_HOUR * HOURS_PER_DAY * DAYS_PER_WEEK // 一週的秒數

// API 核心配置和類型定義
export const API_CONFIG = {
  baseUrl: process.env.API_URL ?? "http://backend:8000/api",
  cookieName: "auth-token",
  cookieMaxAge: SECONDS_PER_WEEK,
  defaultHeaders: {
    "Content-Type": "application/json",
  },
} as const

// HTTP 狀態碼常數
export const HTTP_STATUS = {
  OK: 200,
  BAD_REQUEST: 400,
  UNAUTHORIZED: 401,
  INTERNAL_SERVER_ERROR: 500,
  SERVICE_UNAVAILABLE: 503,
} as const

// 統一的錯誤類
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

// 請求選項類型
export interface RequestOptions<T = unknown> {
  method?: string
  data?: T
  token?: string
  headers?: Record<string, string>
}

export interface ApiRequestOptions<Response, Body> extends RequestOptions<Body> {
  onSuccess?: (result: ApiResponse<Response>) => Promise<void> | void
}

export const isNetworkError = (error: unknown): boolean =>
  typeof error === "object" && error !== null && "code" in error && error.code === "ECONNREFUSED"

export const joinUrl = (...paths: (string | undefined | null)[]): string =>
  paths
    .filter((path): path is string => typeof path === "string" && path.length > 0)
    .map(path => path.replace(/^\/+|\/+$/gu, "")) // 移除開頭和結尾的斜線
    .filter(path => path.length > 0) // 過濾掉空字串
    .join("/")

export const buildFetchOptions = <Response, Body>(
  options: ApiRequestOptions<Response, Body>
): RequestInit => {
  const { method = "POST", token, headers = {}, data } = options

  const requestHeaders: Record<string, string> = {
    ...API_CONFIG.defaultHeaders,
    ...headers,
  }

  if (token != null && token.trim() !== "") {
    requestHeaders.Authorization = `Bearer ${token}`
  }

  const fetchOptions: RequestInit = {
    method,
    headers: requestHeaders,
  }

  if (data != null) {
    fetchOptions.body = JSON.stringify(data)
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

export const isApiResponse = <T>(obj: unknown): obj is ApiResponse<T> =>
  typeof obj === "object" && obj !== null && "data" in obj
