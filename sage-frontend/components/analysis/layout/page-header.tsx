import type { Thesis } from "@/types/models"

export const FALLBACK_TITLE = "Loading..."

export interface AnalysisPageHeaderProps {
  thesis?: Thesis | null
  children?: React.ReactNode
}

export const AnalysisPageHeader = ({ thesis, children }: AnalysisPageHeaderProps) => {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 pb-6">
      <div className="min-w-0 flex-1">
        <h1 className="text-2xl font-bold tracking-tight">Thesis Mistake Analysis Report</h1>
        <p className="mt-1 line-clamp-1 text-sm text-muted-foreground">
          {thesis?.title ?? FALLBACK_TITLE}
        </p>
      </div>
      {children}
    </div>
  )
}
