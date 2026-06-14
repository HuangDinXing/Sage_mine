"use client"

import { AlertTriangle, Check, Loader2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { useThesisStore } from "@/features/thesis-editor/store"

// Compact auto-save indicator for the top bar. Replaces the manual save
// button: the user should never have to think about saving.
export function SaveStatus() {
  const t = useTranslations("thesisEditor.shared")
  const saveStatus = useThesisStore((state) => state.saveStatus)
  const hasUnsavedChanges = useThesisStore((state) => state.hasUnsavedChanges)
  const lastSavedAt = useThesisStore((state) => state.lastSavedAt)

  if (saveStatus === "saving") {
    return (
      <span className="flex items-center gap-1 text-xs text-muted-foreground">
        <Loader2 className="h-3 w-3 animate-spin" />
        {t("saveStatusSaving")}
      </span>
    )
  }

  if (saveStatus === "error") {
    return (
      <span className="flex items-center gap-1 text-xs text-destructive">
        <AlertTriangle className="h-3 w-3" />
        {t("saveStatusError")}
      </span>
    )
  }

  if (hasUnsavedChanges) {
    return (
      <span className="flex items-center gap-1 text-xs text-muted-foreground">
        <span className="h-1.5 w-1.5 rounded-full bg-amber-500" />
        {t("saveStatusPending")}
      </span>
    )
  }

  if (lastSavedAt != null) {
    return (
      <span className="flex items-center gap-1 text-xs text-muted-foreground">
        <Check className="h-3 w-3" />
        {t("saveStatusSaved")}
      </span>
    )
  }

  return null
}
