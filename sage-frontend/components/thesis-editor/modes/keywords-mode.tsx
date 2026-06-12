"use client"

import { useTranslations } from "next-intl"

import { KeywordsForm } from "@/components/thesis-editor/metadata/keywords-form"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export function KeywordsMode() {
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
        <KeywordsForm />
      </div>
    </div>
  )
}
