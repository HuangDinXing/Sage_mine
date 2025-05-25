"use client"

import { useEffect } from "react"

import { NoChanges } from "@/components/no-changes"
import { OptimizationError } from "@/components/optimization-error"
import { OptimizationLoading } from "@/components/optimization-loading"
import { Button } from "@/components/ui/button"
import { useAiOptimization } from "@/hooks/use-ai-optimization"
import { useDiff } from "@/hooks/use-diff"

import { DiffPreview } from "./diff-preview"

interface AiOptimizeViewProps {
  originalContent: string
  onComplete: (newContent: string) => void
  onCancel: () => void
}

export function AiOptimizeView({ originalContent, onComplete, onCancel }: AiOptimizeViewProps) {
  const { optimizedContent, isLoading, error } = useAiOptimization({
    originalContent,
  })

  const { state, actions } = useDiff(originalContent, optimizedContent)

  useEffect(() => {
    if (state.isComplete && state.hasChanges) {
      onComplete(actions.getCurrentText())
    }
  }, [state.isComplete, state.hasChanges, actions, onComplete])

  if (isLoading) {
    return <OptimizationLoading />
  }

  if (error) {
    return <OptimizationError error={error} onCancel={onCancel} />
  }

  if (optimizedContent == originalContent) {
    return <NoChanges onCancel={onCancel} />
  }

  return (
    <div className="flex h-full flex-col">
      <OptimizationHeader
        changesCount={state.pendingChanges.length}
        onApplyAll={actions.applyAll}
        onDiscardAll={actions.discardAll}
        onReset={actions.reset}
      />

      <div className="flex-1 overflow-auto p-4">
        <DiffPreview
          parts={state.parts}
          onApplyChange={actions.applyChange}
          onDiscardChange={actions.discardChange}
        />
      </div>
    </div>
  )
}

interface OptimizationHeaderProps {
  changesCount: number
  onApplyAll: () => void
  onDiscardAll: () => void
  onReset: () => void
}

function OptimizationHeader({
  changesCount,
  onApplyAll,
  onDiscardAll,
  onReset,
}: OptimizationHeaderProps) {
  return (
    <div className="flex items-center justify-between border-b p-4">
      <div className="flex items-center">
        <h3 className="text-lg font-medium">AI Optimizations</h3>
        <span className="ml-2 text-sm text-muted-foreground">{changesCount} changes remaining</span>
      </div>
      <div className="flex items-center gap-2">
        <Button variant="outline" onClick={onReset}>
          Reset
        </Button>
        <Button variant="outline" onClick={onDiscardAll}>
          Cancel
        </Button>
        <Button onClick={onApplyAll}>Apply All Changes</Button>
      </div>
    </div>
  )
}
