import { createApiEndpoint, handleApiError, handleUnauthorized, HTTP_STATUS } from "@/lib/api/core"
import { useAuthStore } from "@/store/auth-store"
import type { ApiResponse } from "@/types/api"

import type { APIError } from "./core"

export interface FileUploadProgress {
  loaded: number
  total: number
  percentage: number
}

export interface FileUploadOptions {
  onProgress?: (progress: FileUploadProgress) => void
  onSuccess?: (response: ApiResponse) => void
  onError?: (error: APIError) => void
  token?: string
}

const PERCENTAGE_MULTIPLIER = 100
const SECONDS_PER_MINUTE = 60
const MS_PER_SECOND = 1000
const MINUTES_TO_MS = SECONDS_PER_MINUTE * MS_PER_SECOND
const UPLOAD_TIMEOUT_MINUTES = 5
const UPLOAD_TIMEOUT_MS = UPLOAD_TIMEOUT_MINUTES * MINUTES_TO_MS
const HTTP_SUCCESS_MIN = 200
const HTTP_SUCCESS_MAX = 300

const isApiResponseLike = (obj: unknown): obj is { data: unknown } =>
  typeof obj === "object" && obj !== null && "data" in obj

const isErrorResponseLike = (obj: unknown): obj is { message: string } =>
  typeof obj === "object" &&
  obj !== null &&
  "message" in obj &&
  typeof (obj as { message: unknown }).message === "string"

// 解析 XHR 回應：成功時取 JSON 的 data 欄位，解析失敗則回傳原始文字
const handleXhrResponse = <T>(xhr: XMLHttpRequest): T => {
  const { responseText } = xhr

  try {
    const parsedResponse = JSON.parse(responseText) as unknown

    if (isApiResponseLike(parsedResponse)) {
      // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion
      return parsedResponse.data as T
    }

    // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion
    return parsedResponse as T
  } catch {
    // eslint-disable-next-line @typescript-eslint/no-unsafe-type-assertion
    return responseText as T
  }
}

const handleUploadError = async (xhr: XMLHttpRequest): Promise<APIError> => {
  let errorMessage = "Upload failed"

  try {
    const errorResponse = JSON.parse(xhr.responseText) as unknown
    if (isErrorResponseLike(errorResponse)) {
      errorMessage = errorResponse.message
    }
  } catch {
    errorMessage = `HTTP ${xhr.status}: ${xhr.statusText}`
  }

  const { APIError } = await import("@/lib/api/core")
  return new APIError(errorMessage, xhr.status)
}

const setupProgressListener = (
  xhr: XMLHttpRequest,
  onProgress?: (progress: FileUploadProgress) => void
): void => {
  if (onProgress != null) {
    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) {
        const progress: FileUploadProgress = {
          loaded: event.loaded,
          total: event.total,
          percentage: Math.round((event.loaded / event.total) * PERCENTAGE_MULTIPLIER),
        }
        onProgress(progress)
      }
    })
  }
}

const handleSuccessResponse = async <T>(
  xhr: XMLHttpRequest,
  onSuccess?: (response: ApiResponse) => void
): Promise<T> => {
  const response = handleXhrResponse<T>(xhr)

  if (onSuccess != null) {
    const apiResponse: ApiResponse<T> = {
      data: response,
      message: null,
    }
    onSuccess(apiResponse)
  }

  return response
}

const handleErrorResponse = async (
  xhr: XMLHttpRequest,
  onError?: (error: APIError) => void
): Promise<never> => {
  const error = await handleUploadError(xhr)

  if (onError != null) {
    onError(error)
  }

  if (xhr.status === HTTP_STATUS.UNAUTHORIZED) {
    await handleUnauthorized()
  }

  throw error
}

// 使用 XMLHttpRequest 的檔案上傳函式，支援進度追蹤
export const uploadFileWithProgress = async <T = unknown>(
  url: string,
  file: File,
  options: FileUploadOptions = {}
): Promise<T> => {
  const { onProgress, onSuccess, onError, token } = options
  const authToken = token ?? useAuthStore.getState().token

  return await new Promise<T>((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    const formData = new FormData()
    formData.append("file", file)

    setupProgressListener(xhr, onProgress)

    xhr.addEventListener("load", async () => {
      try {
        if (xhr.status >= HTTP_SUCCESS_MIN && xhr.status < HTTP_SUCCESS_MAX) {
          const response = await handleSuccessResponse<T>(xhr, onSuccess)
          resolve(response)
        } else {
          await handleErrorResponse(xhr, onError)
        }
      } catch (error) {
        const apiError = handleApiError(error)

        if (onError != null) {
          onError(apiError)
        }

        reject(apiError)
      }
    })

    xhr.addEventListener("error", async () => {
      const { APIError } = await import("@/lib/api/core")
      const apiError = new APIError("Network error occurred", HTTP_STATUS.INTERNAL_SERVER_ERROR)

      if (onError != null) {
        onError(apiError)
      }

      reject(apiError)
    })

    xhr.addEventListener("timeout", async () => {
      const { APIError } = await import("@/lib/api/core")
      const apiError = new APIError("Request timeout", HTTP_STATUS.SERVICE_UNAVAILABLE)

      if (onError != null) {
        onError(apiError)
      }

      reject(apiError)
    })

    xhr.open("POST", createApiEndpoint(url))

    if (authToken != null && authToken.trim() !== "") {
      xhr.setRequestHeader("Authorization", `Bearer ${authToken}`)
    }

    xhr.timeout = UPLOAD_TIMEOUT_MS

    xhr.send(formData)
  })
}
