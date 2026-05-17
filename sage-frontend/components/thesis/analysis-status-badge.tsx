"use client"

import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  PauseCircle,
  StopCircle,
  TrendingUp,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import type { ReviewTaskResult } from "@/types/analysis"

export interface AnalysisStatusBadgeProps {
  reviewTask?: ReviewTaskResult
  onTriggerAnalysis: (id: string) => void
  onViewAnalysis: (id: string) => void
  thesisId: string
  triggeringThesisId: string | null
}

export function AnalysisStatusBadge({
  reviewTask,
  onTriggerAnalysis,
  onViewAnalysis,
  thesisId,
  triggeringThesisId,
}: AnalysisStatusBadgeProps) {
  const baseClass = "h-7 gap-1 text-xs"

  // Helper to stop propagation and prevent default on click handlers
  function handleClick(e: React.MouseEvent, cb?: (id: string) => void) {
    e.preventDefault()
    e.stopPropagation()
    if (cb) cb(thesisId)
  }

  // If there's no review task yet, allow starting analysis.
  if (!reviewTask) {
    const isTriggering = triggeringThesisId === thesisId

    return (
      <Button
        aria-label={isTriggering ? "Analyzing" : "Start Analysis"}
        className={baseClass}
        disabled={isTriggering}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onTriggerAnalysis)}
      >
        {isTriggering ? (
          <>
            <Loader2 className="h-3 w-3 animate-spin" />
            Analyzing
          </>
        ) : (
          <>
            <TrendingUp className="h-3 w-3" />
            Start Analysis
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
        aria-label="Analyzing — click to manage"
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onViewAnalysis)}
      >
        <Loader2 className="h-3 w-3 animate-spin" />
        Analyzing
      </Button>
    )
  }

  if (status === "completed") {
    return (
      <Button
        aria-label="View Analysis"
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onViewAnalysis)}
      >
        <CheckCircle2 className="h-3 w-3 text-green-600" />
        View Analysis
      </Button>
    )
  }

  if (status === "failed") {
    return (
      <Button
        aria-label="View Analysis (failed)"
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onViewAnalysis)}
      >
        <AlertCircle className="h-3 w-3 text-red-600" />
        Failed
      </Button>
    )
  }

  if (status === "paused") {
    return (
      <Button
        aria-label="Analysis paused — click to resume"
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onViewAnalysis)}
      >
        <PauseCircle className="h-3 w-3 text-amber-500" />
        Paused
      </Button>
    )
  }

  if (status === "stopped") {
    return (
      <Button
        aria-label="View partial analysis results"
        className={baseClass}
        size="sm"
        variant="outline"
        onClick={e => handleClick(e, onViewAnalysis)}
      >
        <StopCircle className="h-3 w-3 text-slate-500" />
        Stopped
      </Button>
    )
  }

  // Fallback (pending or unknown)
  return (
    <Button disabled aria-label="Pending" className={baseClass} size="sm" variant="outline">
      <Loader2 className="h-3 w-3 animate-spin" />
      Pending
    </Button>
  )
}

export default AnalysisStatusBadge
