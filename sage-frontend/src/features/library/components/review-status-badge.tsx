"use client"

import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  PauseCircle,
  StopCircle,
  TrendingUp,
} from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import type { ReviewTaskResult } from "@/types/review"

export interface ReviewStatusBadgeProps {
  reviewTask?: ReviewTaskResult
  onTriggerReview: (id: string) => void
  onViewReview: (id: string) => void
  thesisId: string
  isTriggering: boolean
}

export function ReviewStatusBadge({
  reviewTask,
  onTriggerReview,
  onViewReview,
  thesisId,
  isTriggering,
}: ReviewStatusBadgeProps) {
  const t = useTranslations("home")
  const baseClass = "h-7 gap-1 text-xs"

  function handleClick(e: React.MouseEvent, cb?: (id: string) => void) {
    e.preventDefault()
    e.stopPropagation()
    if (cb !== undefined) cb(thesisId)
  }

  // 後端對未分析的論文會回傳 review_task: null，需一併涵蓋 null 與 undefined。
  if (reviewTask == null) {
    return (
      <Button
        aria-label={isTriggering ? t("analyzing") : t("startAnalysis")}
        className={baseClass}
        disabled={isTriggering}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onTriggerReview)}
      >
        {isTriggering ? (
          <>
            <Loader2 className="h-3 w-3 animate-spin" />
            {t("analyzing")}
          </>
        ) : (
          <>
            <TrendingUp className="h-3 w-3" />
            {t("startAnalysis")}
          </>
        )}
      </Button>
    )
  }

  const { status } = reviewTask

  // Use a single Button style for all statuses; vary only the icon and text.
  if (status === "processing") {
    return (
      <Button
        aria-label={t("analyzingManageAria")}
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onViewReview)}
      >
        <Loader2 className="h-3 w-3 animate-spin" />
        {t("analyzing")}
      </Button>
    )
  }

  if (status === "completed") {
    return (
      <Button
        aria-label={t("viewAnalysis")}
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onViewReview)}
      >
        <CheckCircle2 className="h-3 w-3 text-green-600" />
        {t("viewAnalysis")}
      </Button>
    )
  }

  if (status === "failed") {
    return (
      <Button
        aria-label={t("viewAnalysisFailedAria")}
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onViewReview)}
      >
        <AlertCircle className="h-3 w-3 text-red-600" />
        {t("failed")}
      </Button>
    )
  }

  if (status === "paused") {
    return (
      <Button
        aria-label={t("pausedAria")}
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onViewReview)}
      >
        <PauseCircle className="h-3 w-3 text-amber-500" />
        {t("paused")}
      </Button>
    )
  }

  if (status === "stopped") {
    return (
      <Button
        aria-label={t("stoppedAria")}
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={(e) => handleClick(e, onViewReview)}
      >
        <StopCircle className="h-3 w-3 text-slate-500" />
        {t("stopped")}
      </Button>
    )
  }

  // Fallback (pending or unknown)
  return (
    <Button disabled aria-label={t("pending")} className={baseClass} size="sm" variant="outline">
      <Loader2 className="h-3 w-3 animate-spin" />
      {t("pending")}
    </Button>
  )
}
