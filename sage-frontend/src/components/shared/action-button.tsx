import { Loader2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

export interface ActionButtonProps {
  label: string
  icon: React.ReactNode
  onClick?: () => void
  isLoading?: boolean
  disabled?: boolean
  indicator?: boolean
}

export const ActionButton = ({
  label,
  icon,
  onClick,
  isLoading = false,
  disabled = false,
  indicator = false,
}: ActionButtonProps) => (
  <Tooltip>
    <TooltipTrigger asChild>
      <Button
        className="relative h-8 w-8 p-0"
        disabled={disabled}
        size="sm"
        variant="ghost"
        onClick={onClick}
      >
        {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : icon}
        {indicator ? (
          <div className="absolute right-1 top-1 h-2 w-2 rounded-full bg-primary" />
        ) : null}
        <span className="sr-only">{label}</span>
      </Button>
    </TooltipTrigger>
    <TooltipContent>
      <p>{label}</p>
    </TooltipContent>
  </Tooltip>
)
