"use client"

import React, { useState } from "react"

import { CheckIcon, XIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { Line, Part } from "@/hooks/use-diff"
import { PartState, PartType } from "@/hooks/use-diff"
import { cn } from "@/lib/utils"

interface DiffPreviewProps {
  parts: Part[]
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

export function DiffPreview({ parts, onApplyChange, onDiscardChange }: DiffPreviewProps) {
  const [hoveredPartId, setHoveredPartId] = useState<string | null>(null)

  // 過濾掉已處理的變更
  const visibleParts = parts.filter(part => !isPartHidden(part))

  return (
    <div className="relative">
      <div className="overflow-hidden rounded-md border bg-background">
        <table className="w-full border-collapse">
          <tbody>
            {visibleParts.map(part => (
              <DiffPartRow
                key={part.id}
                isHovered={part.id === hoveredPartId}
                part={part}
                onApplyChange={onApplyChange}
                onDiscardChange={onDiscardChange}
                onMouseEnter={() => setHoveredPartId(part.id)}
                onMouseLeave={() => setHoveredPartId(null)}
              />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/**
 * 判斷部分是否應該隱藏
 */
function isPartHidden(part: Part): boolean {
  return (
    (part.type === PartType.Added && part.state === PartState.Discarded) ||
    (part.type === PartType.Removed && part.state === PartState.Applied)
  )
}

/**
 * 判斷部分是否有待處理的變更
 */
function hasChange(part: Part): boolean {
  return (
    part.state === PartState.Pending &&
    part.type !== PartType.Unchanged &&
    part.type !== PartType.Processed
  )
}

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
function DiffLineRow({ line, contentClassName, rowClassName }: DiffLineRowProps) {
  return (
    <tr className={rowClassName}>
      <td className="sticky left-0 w-10 select-none border-r bg-inherit py-0.5 pr-2 text-right text-xs text-muted-foreground">
        {line.lineNumber || ""}
      </td>
      <td className="whitespace-pre-wrap px-3 py-0.5 font-mono text-sm">
        <span className={contentClassName}>{line.content}</span>
      </td>
    </tr>
  )
}

interface ActionButtonsOverlayProps {
  partId: string
  onApplyChange: (partId: string) => void
  onDiscardChange: (partId: string) => void
}

/**
 * 變更操作按鈕覆蓋層
 */
function ActionButtonsOverlay({
  partId,
  onApplyChange,
  onDiscardChange,
}: ActionButtonsOverlayProps) {
  return (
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
}

function ActionButton({
  onClick,
  icon,
  content,
}: {
  onClick: () => void
  icon: React.ReactNode
  content: string
}) {
  return (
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
}
