import { toast } from "sonner"

export const getErrorMessage = (error: unknown): string => {
  if (error instanceof Error) {
    return error.message
  }
  if (typeof error === "string") {
    return error
  }
  return "發生未知錯誤，請稍後再試"
}

export const handleAnalysisError = (error: unknown, context: string): void => {
  const message = getErrorMessage(error)
  console.error(`[${context}]`, error)
  toast.error(message)
}

export const showSuccessToast = (message: string): void => {
  toast.success(message)
}
