"use client"

import { MoveDown, MoveUp, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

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
  removeTooltip,
  disableRemove = false,
}: ItemActionButtonsProps) => {
  const t = useTranslations("thesisEditor.metadata")

  return (
    <div className="flex gap-1">
      <Tooltip>
        <TooltipTrigger asChild>
          <Button disabled={index === 0} size="icon" variant="ghost" onClick={onMoveUp}>
            <MoveUp className="h-4 w-4" />
            <span className="sr-only">{t("moveUp")}</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{t("moveUp")}</p>
        </TooltipContent>
      </Tooltip>

      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            disabled={index === totalItems - 1}
            size="icon"
            variant="ghost"
            onClick={onMoveDown}
          >
            <MoveDown className="h-4 w-4" />
            <span className="sr-only">{t("moveDown")}</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{t("moveDown")}</p>
        </TooltipContent>
      </Tooltip>

      <Tooltip>
        <TooltipTrigger asChild>
          <Button disabled={disableRemove} size="icon" variant="ghost" onClick={onRemove}>
            <Trash2 className="h-4 w-4" />
            <span className="sr-only">{t("remove")}</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{removeTooltip ?? t("removeItem")}</p>
        </TooltipContent>
      </Tooltip>
    </div>
  )
}
