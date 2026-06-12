"use client"

import { FileText, Plus, Upload } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"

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
    <Empty className="border py-20">
      <EmptyHeader>
        <EmptyMedia className="rounded-full bg-primary/10 text-primary" variant="icon">
          <FileText />
        </EmptyMedia>
        <EmptyTitle>{t("emptyTitle")}</EmptyTitle>
        <EmptyDescription>{t("emptyDescription")}</EmptyDescription>
      </EmptyHeader>
      <EmptyContent>
        <div className="flex flex-wrap items-center justify-center gap-2">
          <ThesisUpload trigger={uploadTrigger} />
          <Button className="gap-2" disabled={isCreateLoading} onClick={onCreate}>
            <Plus className="h-4 w-4" />
            {isCreateLoading ? t("creating") : t("newThesis")}
          </Button>
        </div>
      </EmptyContent>
    </Empty>
  )
}
