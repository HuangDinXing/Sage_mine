"use client"

import React, { useEffect, useState } from "react"

import { CheckIcon, XIcon } from "lucide-react"

import { NoChanges } from "@/components/thesis-editor/diff/no-changes"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { Line, Part } from "@/hooks/use-diff"
import { PartState, PartType, useDiff } from "@/hooks/use-diff"
import { cn } from "@/lib/utils"

interface DiffEditorProps {
  originContent: string
  optimizedContent: string
  onComplete: (content: string) => void
  onCancel: () => void
}

export function DiffEditor({
  originContent,
  optimizedContent,
  onComplete,
  onCancel,
}: DiffEditorProps) {
  const {
    state: { parts, isComplete, hasChanges, pendingChanges },
    actions: { applyChange, discardChange, getCurrentText, applyAll, discardAll, reset },
  } = useDiff(originContent, optimizedContent)

  const [hoveredPartId, setHoveredPartId] = useState<string | null>(null)

  // 過濾掉已處理的變更
  const visibleParts = parts.filter(part => !isPartHidden(part))

  useEffect(() => {
    if (isComplete && hasChanges) {
      onComplete(getCurrentText())
    }
  }, [isComplete, hasChanges, onComplete, getCurrentText])

  // 如果沒有變更，顯示無變更畫面
  if (!hasChanges) {
    return <NoChanges onClose={onCancel} />
  }

  return (
    <div className="flex h-full flex-col">
      <DiffHeader
        changesCount={pendingChanges.length}
        onApplyAll={applyAll}
        onDiscardAll={discardAll}
        onReset={reset}
      />

      <div className="flex-1 overflow-auto p-4">
        <div className="relative">
          <div className="overflow-hidden rounded-md border bg-background">
            <table className="w-full border-collapse">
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
    </div>
  )
}

/**
 * 判斷部分是否應該隱藏
 */
const isPartHidden = (part: Part): boolean =>
  (part.type === PartType.Added && part.state === PartState.Discarded) ||
  (part.type === PartType.Removed && part.state === PartState.Applied)

/**
 * 判斷部分是否有待處理的變更
 */
const hasChange = (part: Part): boolean =>
  part.state === PartState.Pending &&
  part.type !== PartType.Unchanged &&
  part.type !== PartType.Processed

/**
 * 獲取行的樣式類名
 */
function getRowStyles(part: Part): {
  contentClassName: string
  rowClassName: string
} {
  let contentClassName = ""
  let rowClassName = ""

  if (part.type === PartType.Removed && part.state === PartState.Pending) {
    contentClassName = "text-red-800 dark:text-red-300"
    rowClassName = "bg-red-50 dark:bg-red-900/20"
  } else if (part.type === PartType.Added && part.state === PartState.Pending) {
    contentClassName = "text-green-800 dark:text-green-300"
    rowClassName = "bg-green-50 dark:bg-green-900/20"
  }

  return { contentClassName, rowClassName }
}

interface DiffPartRowProps {
  part: Part
  isHovered: boolean
  onMouseEnter: () => void
  onMouseLeave: () => void
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

/**
 * 單個 diff 部分的行組件
 */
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
    <tr
      className={cn("relative group", partHasChange && "hover:bg-muted/20")}
      onMouseEnter={partHasChange ? onMouseEnter : undefined}
      onMouseLeave={partHasChange ? onMouseLeave : undefined}
    >
      <td className="border-0 p-0 align-top">
        <table className="w-full border-collapse">
          <colgroup>
            <col style={{ width: "45px" }} />
            <col />
          </colgroup>
          <tbody>
            {part.lines.map((line: Line) => (
              <DiffLineRow
                key={line.id}
                contentClassName={contentClassName}
                line={line}
                rowClassName={rowClassName}
              />
            ))}
          </tbody>
        </table>
      </td>

      {/* 變更控制按鈕 */}
      {partHasChange && isHovered ? (
        <ActionButtonsOverlay
          partId={part.id}
          onApplyChange={onApplyChange}
          onDiscardChange={onDiscardChange}
        />
      ) : null}
    </tr>
  )
}

interface DiffLineRowProps {
  line: Line
  contentClassName: string
  rowClassName: string
}

/**
 * 單行內容組件
 */
const DiffLineRow = ({ line, contentClassName, rowClassName }: DiffLineRowProps) => (
  <tr className={rowClassName}>
    <td className="sticky left-0 w-10 select-none border-r bg-inherit py-0.5 pr-2 text-right text-xs text-muted-foreground">
      {line.lineNumber || ""}
    </td>
    <td className="whitespace-pre-wrap px-3 py-0.5 font-mono text-sm">
      <span className={contentClassName}>{line.content}</span>
    </td>
  </tr>
)

interface ActionButtonsOverlayProps {
  partId: string
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

/**
 * 變更操作按鈕覆蓋層
 */
const ActionButtonsOverlay = ({
  partId,
  onApplyChange,
  onDiscardChange,
}: ActionButtonsOverlayProps) => (
  <td className="absolute right-2 top-1 z-10 flex items-center gap-1 rounded-md border bg-popover p-1 align-top shadow-md">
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
  </td>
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
  <TooltipProvider>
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
  </TooltipProvider>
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
