import { ArrowLeft, Loader2, RefreshCw, Trash2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { AnalysisTaskStatus } from "@/types/analysis"

export const FALLBACK_TITLE = "Loading..."

export interface HeaderActionsProps {
  status?: AnalysisTaskStatus | null
  isTriggering: boolean
  isDeleting: boolean
  onTrigger: () => void
  onDelete: () => void
  onBack: () => void
}

const getTriggerButtonText = (status?: AnalysisTaskStatus | null, isTriggering?: boolean): string => {
  if (isTriggering) return "Analyzing..."
  return status ? "Re-analyze" : "Start Analysis"
}

const getTriggerButtonIcon = (isTriggering: boolean) => {
  if (isTriggering) {
    return <Loader2 className="mr-2 h-4 w-4 animate-spin" />
  }
  return <RefreshCw className="mr-2 h-4 w-4" />
}

const getDeleteButtonContent = (isDeleting: boolean) => {
  if (isDeleting) {
    return (
      <>
        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        Deleting...
      </>
    )
  }
  return (
    <>
      <Trash2 className="mr-2 h-4 w-4" />
      Delete
    </>
  )
}

export const HeaderActions = ({
  status,
  isTriggering,
  isDeleting,
  onTrigger,
  onDelete,
  onBack,
}: HeaderActionsProps) => {
  const isProcessing = status === "processing"
  const triggerDisabled = isProcessing || status === "pending" || isTriggering
  const deleteDisabled = isProcessing || isDeleting

  return (
    <div className="flex flex-wrap gap-2">
      <Button size="sm" variant="outline" onClick={onBack}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        Back to List
      </Button>

      <Button
        disabled={triggerDisabled}
        size="sm"
        variant="outline"
        onClick={onTrigger}
      >
        {getTriggerButtonIcon(isTriggering)}
        {getTriggerButtonText(status, isTriggering)}
      </Button>

      <Button
        disabled={deleteDisabled}
        size="sm"
        variant="outline"
        className="text-destructive hover:bg-destructive/10"
        onClick={onDelete}
      >
        {getDeleteButtonContent(isDeleting)}
      </Button>
    </div>
  )
}
