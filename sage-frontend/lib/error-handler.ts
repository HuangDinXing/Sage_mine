import { toast } from "sonner"

export const getErrorMessage = (error: unknown, fallbackMessage: string): string => {
  if (error instanceof Error) {
    return error.message
  }
  if (typeof error === "string") {
    return error
  }
  return fallbackMessage
}

/**
 * @param context 僅用於 console 記錄的開發者字串（不需翻譯）
 * @param fallbackMessage 無法取得錯誤訊息時顯示給使用者的已翻譯字串
 */
export const handleAnalysisError = (
  error: unknown,
  context: string,
  fallbackMessage: string
): void => {
  const message = getErrorMessage(error, fallbackMessage)
  console.error(`[${context}]`, error)
  toast.error(message)
}

export const showSuccessToast = (message: string): void => {
  toast.success(message)
}
