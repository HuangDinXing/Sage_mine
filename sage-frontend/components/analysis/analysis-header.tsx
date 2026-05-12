import { ArrowLeft, Loader2, PauseCircle, RefreshCw, Square, Trash2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import type { ReviewTaskStatus } from "@/types/analysis"

export const FALLBACK_TITLE = "Loading..."

export interface HeaderActionsProps {
  status?: ReviewTaskStatus | null
  isTriggering: boolean
  isStopping: boolean
  isPausing: boolean
  isDeleting: boolean
  onTrigger: () => void
  onStop: () => void
  onPause: () => void
  onDelete: () => void
  onBack: () => void
}

const getTriggerButtonText = (status?: ReviewTaskStatus | null, isTriggering?: boolean): string => {
  if (isTriggering) return "Analyzing..."
  if (status === "paused") return "Continue Analysis"
  if (!status || status === "pending") return "Start Analysis"
  return "Re-analyze"
}

export const HeaderActions = ({
  status,
  isTriggering,
  isStopping,
  isPausing,
  isDeleting,
  onTrigger,
  onStop,
  onPause,
  onDelete,
  onBack,
}: HeaderActionsProps) => {
  const isProcessing = status === "processing"
  const stopPauseDisabled = isStopping || isPausing

  return (
    <div className="flex flex-wrap gap-2">
      <Button size="sm" variant="outline" onClick={onBack}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        Back to List
      </Button>

      {isProcessing ? (
        <>
          <Button
            disabled={stopPauseDisabled}
            size="sm"
            variant="outline"
            className="text-destructive hover:bg-destructive/10"
            onClick={onStop}
          >
            {isStopping ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Square className="mr-2 h-4 w-4" />
            )}
            {isStopping ? "Stopping..." : "Stop"}
          </Button>

          <Button
            disabled={stopPauseDisabled}
            size="sm"
            variant="outline"
            onClick={onPause}
          >
            {isPausing ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <PauseCircle className="mr-2 h-4 w-4" />
            )}
            {isPausing ? "Pausing..." : "Pause"}
          </Button>
        </>
      ) : (
        <>
          <Button
            disabled={status === "pending" || isTriggering}
            size="sm"
            variant="outline"
            onClick={onTrigger}
          >
            {isTriggering ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="mr-2 h-4 w-4" />
            )}
            {getTriggerButtonText(status, isTriggering)}
          </Button>

          {status && status !== "pending" && (
            <Button
              disabled={isDeleting}
              size="sm"
              variant="outline"
              className="text-destructive hover:bg-destructive/10"
              onClick={onDelete}
            >
              {isDeleting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Deleting...
                </>
              ) : (
                <>
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </>
              )}
            </Button>
          )}
        </>
      )}
    </div>
  )
}
