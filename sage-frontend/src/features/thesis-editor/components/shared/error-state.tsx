"use client"

import { AlertTriangle } from "lucide-react"
import { useTranslations } from "next-intl"

interface ErrorStateProps {
  error: string | Error
  onRetry?: () => void
  className?: string
}

export function ErrorState({ error, onRetry, className = "" }: ErrorStateProps) {
  const t = useTranslations("thesisEditor.shared")
  const errorMessage = typeof error === "string" ? error : error.message

  return (
    <div
      className={`flex h-full flex-col items-center justify-center space-y-4 text-muted-foreground ${className}`}
    >
      <AlertTriangle className="h-12 w-12 text-destructive" />
      <div className="text-center">
        <p className="text-sm font-medium">{t("somethingWentWrong")}</p>
        <p className="mt-1 text-xs text-muted-foreground">{errorMessage}</p>
      </div>
      {onRetry != null ? (
        <button
          className="rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground hover:bg-primary/90"
          onClick={onRetry}
        >
          {t("tryAgain")}
        </button>
      ) : null}
    </div>
  )
}
