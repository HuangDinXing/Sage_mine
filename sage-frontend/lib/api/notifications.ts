import { createTranslator } from "next-intl"

import { defaultLocale, isLocale, LOCALE_COOKIE } from "@/i18n/config"
import type { Locale } from "@/i18n/config"
import enMessages from "@/messages/en.json"
import zhTWMessages from "@/messages/zh-TW.json"

import type { APIError } from "./core"

// 此模組在 React context 之外被 API client 呼叫，
// 無法使用 useTranslations，改以 cookie 判斷 locale + createTranslator 處理。
function getClientLocale(): Locale {
  const prefix = `${LOCALE_COOKIE}=`
  const entry = document.cookie.split("; ").find((part) => part.startsWith(prefix))
  const candidate = entry == null ? undefined : decodeURIComponent(entry.slice(prefix.length))
  return isLocale(candidate) ? candidate : defaultLocale
}

function getToastsTranslator() {
  const locale = getClientLocale()
  const messages = locale === "zh-TW" ? zhTWMessages : enMessages
  return createTranslator({ locale, messages, namespace: "toasts" })
}

export async function notifySuccessMessage(message: string): Promise<void> {
  const isServer = typeof window === "undefined"

  if (isServer) {
    return
  }

  // 動態導入 toast，避免服務端執行時出錯
  const { toast } = await import("@/hooks/use-toast")
  const t = getToastsTranslator()
  toast({
    title: t("notificationTitle"),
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
  const t = getToastsTranslator()
  toast({
    title: t("errorTitle"),
    description: error.message,
    variant: "destructive",
  })
}
