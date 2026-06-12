"use client"

import { useTranslations } from "next-intl"

import { AuthorsForm } from "@/components/thesis-editor/metadata/authors-form"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export function AuthorsMode() {
  const t = useTranslations("thesisEditor.shared")
  const { thesis } = useThesisDataContext()

  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl py-12 text-center">
          <p className="text-muted-foreground">{t("noThesisLoaded")}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl space-y-6">
        <AuthorsForm />
      </div>
    </div>
  )
}
