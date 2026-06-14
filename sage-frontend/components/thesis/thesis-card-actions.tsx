"use client"

import { FileSearch, MoreVertical, Trash2, TrendingUp } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import type { Thesis } from "@/types"

export interface ThesisCardActionsProps {
  onDelete: (id: string) => void
  onTriggerAnalysis: (id: string) => void
  onViewAnalysis: (id: string) => void
  thesis: Thesis
}

export const ThesisCardActions = ({
  onDelete,
  onTriggerAnalysis,
  onViewAnalysis,
  thesis,
}: ThesisCardActionsProps) => {
  const t = useTranslations("home")

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          aria-label={t("openThesisActionsAria")}
          className="h-8 w-8"
          size="icon"
          title={t("actions")}
          variant="ghost"
          onClick={(e) => {
            e.preventDefault()
            e.stopPropagation()
          }}
        >
          <MoreVertical className="h-4 w-4" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>{t("actions")}</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {thesis.review_task?.status === "completed" ? (
          <DropdownMenuItem onClick={() => onViewAnalysis(thesis.id)}>
            <FileSearch className="mr-2 h-4 w-4" />
            {t("viewAnalysisResults")}
          </DropdownMenuItem>
        ) : null}
        <DropdownMenuItem
          disabled={
            thesis.review_task?.status === "processing" || thesis.review_task?.status === "pending"
          }
          onClick={() => onTriggerAnalysis(thesis.id)}
        >
          <TrendingUp className="mr-2 h-4 w-4" />
          {thesis.review_task ? t("reAnalyze") : t("startAnalysis")}
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem
          className="text-destructive focus:text-destructive"
          onClick={() => onDelete(thesis.id)}
        >
          <Trash2 className="mr-2 h-4 w-4" />
          {t("deleteThesis")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}

export default ThesisCardActions
