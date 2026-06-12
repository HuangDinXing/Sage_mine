"use client"

import { useTranslations } from "next-intl"

import { ReferencesForm } from "@/components/thesis-editor/metadata/references-form"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export function ReferencesMode() {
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
        <ReferencesForm />
      </div>
    </div>
  )
}
