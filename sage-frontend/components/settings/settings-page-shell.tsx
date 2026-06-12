import { Skeleton } from "@/components/ui/skeleton"

// Settings page scaffold (dashboard-01 style): the page title lives in the
// layout header bar, so content starts directly with the form. All settings
// pages share the same column width so navigation never shifts the layout.
export const SettingsPageShell = ({
  children,
  isLoading,
}: {
  children: React.ReactNode
  isLoading: boolean
}) => (
  <div className="container mx-auto max-w-2xl p-6">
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
