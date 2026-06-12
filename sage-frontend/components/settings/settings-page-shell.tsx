import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

import type { LucideIcon } from "lucide-react"

export const SettingsPageShell = ({
  children,
  description,
  icon: Icon,
  isLoading,
  title,
  widthClassName = "max-w-2xl",
}: {
  children: React.ReactNode
  description: string
  icon: LucideIcon
  isLoading: boolean
  title: string
  widthClassName?: string
}) => (
  <div className={cn("container mx-auto p-6", widthClassName)}>
    <div className="mb-6">
      <div className="flex items-center gap-2 text-lg font-semibold">
        <Icon className="h-5 w-5" />
        <span>{title}</span>
      </div>
      <p className="text-sm text-muted-foreground">{description}</p>
    </div>

    {isLoading ? (
      <div className="space-y-4">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-32" />
      </div>
    ) : (
      children
    )}
  </div>
)
