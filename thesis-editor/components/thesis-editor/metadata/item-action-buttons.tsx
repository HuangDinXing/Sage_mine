"use client"

import { MoveDown, MoveUp, Trash2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

interface ItemActionButtonsProps {
  index: number
  totalItems: number
  onMoveUp: () => void
  onMoveDown: () => void
  onRemove: () => void
  removeTooltip?: string
  disableRemove?: boolean
}

export const ItemActionButtons = ({
  index,
  totalItems,
  onMoveUp,
  onMoveDown,
  onRemove,
  removeTooltip = "Remove item",
  disableRemove = false,
}: ItemActionButtonsProps) => (
  <div className="flex gap-1">
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button disabled={index === 0} size="icon" variant="ghost" onClick={onMoveUp}>
            <MoveUp className="h-4 w-4" />
            <span className="sr-only">Move Up</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Move up</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>

    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            disabled={index === totalItems - 1}
            size="icon"
            variant="ghost"
            onClick={onMoveDown}
          >
            <MoveDown className="h-4 w-4" />
            <span className="sr-only">Move Down</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Move down</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>

    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button disabled={disableRemove} size="icon" variant="ghost" onClick={onRemove}>
            <Trash2 className="h-4 w-4" />
            <span className="sr-only">Remove</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{removeTooltip}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  </div>
)
