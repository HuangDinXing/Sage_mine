import { ArrowLeft, Loader2, PauseCircle, RefreshCw, Square, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import type { ReviewTaskStatus } from "@/types/analysis"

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

const getTriggerButtonKey = (status?: ReviewTaskStatus | null, isTriggering?: boolean): string => {
  if (isTriggering) return "analyzing"
  if (status === "paused") return "continueAnalysis"
  if (!status || status === "pending") return "startAnalysis"
  return "reanalyze"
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
  const t = useTranslations("analysis")
  const tCommon = useTranslations("common")
  const isProcessing = status === "processing"
  const stopPauseDisabled = isStopping || isPausing

  return (
    <div className="flex flex-wrap gap-2">
      <Button size="sm" variant="outline" onClick={onBack}>
        <ArrowLeft className="mr-2 h-4 w-4" />
        {t("backToList")}
      </Button>

      {isProcessing ? (
        <>
          <Button
            className="text-destructive hover:bg-destructive/10"
            disabled={stopPauseDisabled}
            size="sm"
            variant="outline"
            onClick={onStop}
          >
            {isStopping ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <Square className="mr-2 h-4 w-4" />
            )}
            {isStopping ? t("stopping") : t("stop")}
          </Button>

          <Button disabled={stopPauseDisabled} size="sm" variant="outline" onClick={onPause}>
            {isPausing ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <PauseCircle className="mr-2 h-4 w-4" />
            )}
            {isPausing ? t("pausing") : t("pause")}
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
            {t(getTriggerButtonKey(status, isTriggering))}
          </Button>

          {status && status !== "pending" ? (
            <Button
              className="text-destructive hover:bg-destructive/10"
              disabled={isDeleting}
              size="sm"
              variant="outline"
              onClick={onDelete}
            >
              {isDeleting ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {tCommon("deleting")}
                </>
              ) : (
                <>
                  <Trash2 className="mr-2 h-4 w-4" />
                  {tCommon("delete")}
                </>
              )}
            </Button>
          ) : null}
        </>
      )}
    </div>
  )
}
