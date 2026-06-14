"use client"

import { useEffect } from "react"

import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"

export default function Error({
  error,
  reset,
}: {
  error: Error & { digest?: string }
  reset: () => void
}) {
  const t = useTranslations("errors")

  useEffect(() => {
    // Log the error to an error reporting service
    console.error(error)
  }, [error])

  return (
    <div className="flex min-h-screen flex-col items-center justify-center">
      <div className="text-center">
        <h1 className="mb-4 text-4xl font-bold text-red-600">{t("somethingWentWrong")}</h1>
        <p className="mb-8 text-gray-600 dark:text-gray-400">{t("errorDescription")}</p>
        <Button onClick={reset}>{t("tryAgain")}</Button>
      </div>
    </div>
  )
}
