"use client"

import { useTranslations } from "next-intl"

import { LoadingSpinner } from "@/features/thesis-editor/components/shared/loading-spinner"

interface LoadingStateProps {
  message?: string
  className?: string
}

export const LoadingState = ({ message, className = "" }: LoadingStateProps) => {
  const t = useTranslations("common")

  return (
    <div
      className={`flex h-full flex-col items-center justify-center space-y-4 text-muted-foreground ${className}`}
    >
      <LoadingSpinner size="lg" />
      <p className="text-sm">{message ?? t("loading")}</p>
    </div>
  )
}
