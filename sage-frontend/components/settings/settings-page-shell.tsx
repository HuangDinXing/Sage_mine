import { Skeleton } from "@/components/ui/skeleton"
import { cn } from "@/lib/utils"

// Width-constrained container for settings pages with a loading skeleton.
// The page title lives in the layout header (PageTitle), not here.
export const SettingsPageShell = ({
  children,
  isLoading,
  widthClassName = "max-w-2xl",
}: {
  children: React.ReactNode
  isLoading: boolean
  widthClassName?: string
}) => (
  <div className={cn("container mx-auto p-6", widthClassName)}>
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
