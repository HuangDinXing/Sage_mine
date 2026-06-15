import { useTranslations } from "next-intl"

import type { Thesis } from "@/types/thesis"

export interface AnalysisPageHeaderProps {
  /** Thesis whose title is shown as the subtitle; a loading label shows until it resolves. */
  thesis?: Thesis | null
  /** Optional inline status indicator rendered next to the page title. */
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
  const t = useTranslations("analysis")
  const tCommon = useTranslations("common")

  return (
    <div className="flex flex-wrap items-center justify-between gap-4 pb-6">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-bold tracking-tight">{t("reportTitle")}</h1>
          {statusPill}
        </div>
        <p className="mt-1 line-clamp-1 text-sm text-muted-foreground">
          {thesis?.title ?? tCommon("loading")}
        </p>
        {subtitle}
      </div>
      {children}
    </div>
  )
}
