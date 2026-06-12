"use client"

import { FileText, Plus, Upload } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"

import { ThesisUpload } from "./thesis-upload"

export interface ThesisEmptyStateProps {
  isCreateLoading?: boolean
  onCreate?: () => void
}

export default function ThesisEmptyState({
  isCreateLoading = false,
  onCreate,
}: ThesisEmptyStateProps) {
  const t = useTranslations("home")

  const uploadTrigger = (
    <Button className="gap-2" variant="outline">
      <Upload className="h-4 w-4" />
      {t("upload")}
    </Button>
  )

  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed px-6 py-20 text-center">
      <div className="rounded-full bg-primary/10 p-4">
        <FileText className="h-8 w-8 text-primary" />
      </div>
      <h2 className="mt-4 text-lg font-semibold">{t("emptyTitle")}</h2>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">{t("emptyDescription")}</p>
      <div className="mt-6 flex flex-wrap items-center justify-center gap-2">
        <ThesisUpload trigger={uploadTrigger} />
        <Button className="gap-2" disabled={isCreateLoading} onClick={onCreate}>
          <Plus className="h-4 w-4" />
          {isCreateLoading ? t("creating") : t("newThesis")}
        </Button>
      </div>
    </div>
  )
}
