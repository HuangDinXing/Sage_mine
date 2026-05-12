import type { Thesis } from "@/types/models"

export const FALLBACK_TITLE = "Loading..."

export interface AnalysisPageHeaderProps {
  /** Optional inline status indicator rendered next to the page title. */
  thesis?: Thesis | null
  statusPill?: React.ReactNode
  subtitle?: React.ReactNode
  children?: React.ReactNode
}

export const AnalysisPageHeader = ({
  thesis,
  statusPill,
  subtitle,
  children,
}: AnalysisPageHeaderProps) => {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 pb-6">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight">Thesis Mistake Analysis Report</h1>
          {statusPill}
        </div>
        <p className="mt-1 line-clamp-1 text-sm text-muted-foreground">
          {thesis?.title ?? FALLBACK_TITLE}
        </p>
        {subtitle}
      </div>
      {children}
    </div>
  )
}
