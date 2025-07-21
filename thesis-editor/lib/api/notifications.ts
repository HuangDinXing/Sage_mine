import type { APIError } from "./core"

export async function notifySuccessMessage(message: string): Promise<void> {
  const isServer = typeof window === "undefined"

  if (isServer) {
    return
  }

  // 動態導入 toast，避免服務端執行時出錯
  const { toast } = await import("@/hooks/use-toast")
  toast({
    title: "通知",
    description: message,
  })
}

export async function notifyErrorMessage(error: APIError): Promise<void> {
  const isServer = typeof window === "undefined"
  if (isServer) {
    return
  }

  // 動態導入 toast，避免服務端執行時出錯
  const { toast } = await import("@/hooks/use-toast")
  toast({
    title: "錯誤",
    description: error.message,
    variant: "destructive",
  })
}
