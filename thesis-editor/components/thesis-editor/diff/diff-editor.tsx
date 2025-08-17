"use client"

import React, { useEffect, useState } from "react"

import { CheckIcon, XIcon } from "lucide-react"

import { NoChanges } from "@/components/thesis-editor/diff/no-changes"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { Line, Part } from "@/hooks/use-diff"
import { PartState, PartType, useDiff } from "@/hooks/use-diff"
import { cn } from "@/lib/utils"

interface DiffEditorProps {
  originContent: string
  optimizedContent?: string
  operationsParts?: Part[] | null
  onComplete: (content: string) => void
  onCancel: () => void
}

export function DiffEditor({
  originContent,
  optimizedContent,
  operationsParts = null,
  onComplete,
  onCancel,
}: DiffEditorProps) {
  const {
    state: { parts, isComplete, hasChanges, pendingChanges },
    actions: { applyChange, discardChange, getCurrentText, applyAll, discardAll, reset },
  } = useDiff(originContent, optimizedContent ?? null, operationsParts)

  const [hoveredPartId, setHoveredPartId] = useState<string | null>(null)

  const visibleParts = parts.filter(part => !isPartHidden(part))

  useEffect(() => {
    if (isComplete && hasChanges) {
      onComplete(getCurrentText())
    }
  }, [isComplete, hasChanges, onComplete, getCurrentText])

  if (!hasChanges) {
    return <NoChanges onClose={onCancel} />
  }

  return (
    <div className="flex h-full flex-col overflow-auto">
      <DiffHeader
        changesCount={pendingChanges.length}
        onApplyAll={applyAll}
        onDiscardAll={discardAll}
        onReset={reset}
      />

      <div className="flex-1 overflow-auto">
        <div className="max-w-full">
          <table className="w-full table-fixed border-collapse rounded-md border bg-background">
            <colgroup>
              <col className="w-12" />
              <col />
            </colgroup>
            <tbody>
              {visibleParts.map(part => (
                <DiffPartRow
                  key={part.id}
                  isHovered={part.id === hoveredPartId}
                  part={part}
                  onApplyChange={applyChange}
                  onDiscardChange={discardChange}
                  onMouseEnter={() => setHoveredPartId(part.id)}
                  onMouseLeave={() => setHoveredPartId(null)}
                />
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

const isPartHidden = (part: Part): boolean =>
  (part.type === PartType.Added && part.state === PartState.Discarded) ||
  (part.type === PartType.Removed && part.state === PartState.Applied)

const hasChange = (part: Part): boolean =>
  part.state === PartState.Pending &&
  part.type !== PartType.Unchanged &&
  part.type !== PartType.Processed

const getRowStyles = (part: Part) => {
  if (part.type === PartType.Removed && part.state === PartState.Pending) {
    return {
      contentClassName: "text-red-800 dark:text-red-300",
      rowClassName: "bg-red-50 dark:bg-red-900/20",
    }
  }

  if (part.type === PartType.Added && part.state === PartState.Pending) {
    return {
      contentClassName: "text-green-800 dark:text-green-300",
      rowClassName: "bg-green-50 dark:bg-green-900/20",
    }
  }

  return { contentClassName: "", rowClassName: "" }
}

interface DiffPartRowProps {
  part: Part
  isHovered: boolean
  onMouseEnter: () => void
  onMouseLeave: () => void
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

function DiffPartRow({
  part,
  isHovered,
  onMouseEnter,
  onMouseLeave,
  onApplyChange,
  onDiscardChange,
}: DiffPartRowProps) {
  const partHasChange = hasChange(part)
  const { contentClassName, rowClassName } = getRowStyles(part)

  return (
    <>
      {part.lines.map((line: Line, index: number) => (
        <tr
          key={line.id}
          className={cn("relative group", rowClassName, partHasChange && "hover:bg-muted/20")}
          onMouseEnter={partHasChange ? onMouseEnter : undefined}
          onMouseLeave={partHasChange ? onMouseLeave : undefined}
        >
          <td className="w-12 select-none border-r bg-inherit py-0.5 pr-2 text-right align-top text-xs text-muted-foreground">
            {line.lineNumber || ""}
          </td>
          <td className="relative break-words px-3 py-0.5 align-top font-mono text-sm">
            <div className="overflow-wrap-anywhere whitespace-pre-wrap break-words">
              <span className={contentClassName}>{line.content}</span>
            </div>

            {partHasChange && isHovered && index === 0 ? (
              <div className="absolute right-2 top-1 z-10">
                <ActionButtonsOverlay
                  partId={part.id}
                  onApplyChange={onApplyChange}
                  onDiscardChange={onDiscardChange}
                />
              </div>
            ) : null}
          </td>
        </tr>
      ))}
    </>
  )
}

interface ActionButtonsOverlayProps {
  partId: string
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

const ActionButtonsOverlay = ({
  partId,
  onApplyChange,
  onDiscardChange,
}: ActionButtonsOverlayProps) => (
  <div className="flex items-center gap-1 rounded-md border bg-popover p-1 shadow-md">
    <ActionButton
      content="Apply change"
      icon={<CheckIcon className="h-3 w-3 text-primary" />}
      onClick={() => onApplyChange(partId)}
    />
    <ActionButton
      content="Discard change"
      icon={<XIcon className="h-3 w-3 text-destructive" />}
      onClick={() => onDiscardChange(partId)}
    />
  </div>
)

const ActionButton = ({
  onClick,
  icon,
  content,
}: {
  onClick: () => void
  icon: React.ReactNode
  content: string
}) => (
  <Tooltip>
    <TooltipTrigger asChild>
      <Button
        className="h-6 w-6 p-0"
        size="sm"
        variant="ghost"
        onClick={e => {
          e.stopPropagation()
          onClick()
        }}
      >
        {icon}
      </Button>
    </TooltipTrigger>
    <TooltipContent>
      <p>{content}</p>
    </TooltipContent>
  </Tooltip>
)

interface DiffHeaderProps {
  changesCount: number
  onApplyAll: () => void
  onDiscardAll: () => void
  onReset: () => void
}

const DiffHeader = ({ changesCount, onApplyAll, onDiscardAll, onReset }: DiffHeaderProps) => (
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
