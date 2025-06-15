"use client"

import { Plus } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

interface AddItemButtonProps {
  onClick: () => void
  label: string
  tooltip: string
}

export const AddItemButton = ({ onClick, label, tooltip }: AddItemButtonProps) => (
  <TooltipProvider>
    <Tooltip>
      <TooltipTrigger asChild>
        <Button className="w-full" variant="outline" onClick={onClick}>
          <Plus className="mr-2 h-4 w-4" />
          {label}
        </Button>
      </TooltipTrigger>
      <TooltipContent>
        <p>{tooltip}</p>
      </TooltipContent>
    </Tooltip>
  </TooltipProvider>
)
