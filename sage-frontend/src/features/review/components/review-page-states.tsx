"use client"

import { useCallback, useMemo } from "react"

import {
  AlertCircle,
  CheckCircle2,
  CircleOff,
  FileSearch,
  Hourglass,
  Loader2,
  PauseCircle,
} from "lucide-react"
import { useTranslations } from "next-intl"

import { BorderBeam } from "@/components/magicui/border-beam"
import {
  useReviewActions,
  useReviewData,
  useReviewUIState,
} from "@/features/review/context/review-context"
import type { ReviewStats, ReviewTaskStatus } from "@/types/review"
import type { Thesis } from "@/types/thesis"

import { ReviewPageHeader } from "./layout/page-header"
import { FilterControls } from "./review-filters"
import { HeaderActions } from "./review-header"
import { MistakesByRuleType } from "./review-mistakes-display"
import { InteractiveBarChart, StatisticsCards } from "./review-statistics"
import { calculateRuleTypeDistribution, exportToXLSX } from "./review-utils"

const TOP_RULE_TYPES_COUNT = 3

// ─── Status pill (header inline indicator) ───────────────────────────────────

const PILL_CONFIG: Record<
  Exclude<ReviewTaskStatus, "completed">,
  { dotClassName: string; labelKey: string; pillClassName: string }
> = {
  pending: {
    dotClassName: "bg-slate-400",
    labelKey: "status.queued",
    pillClassName:
      "border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-800 dark:bg-slate-900/40 dark:text-slate-300",
  },
  processing: {
    dotClassName: "bg-blue-500 animate-pulse",
    labelKey: "status.analyzing",
    pillClassName:
      "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-900 dark:bg-blue-950/40 dark:text-blue-300",
  },
  paused: {
    dotClassName: "bg-amber-500",
    labelKey: "status.paused",
    pillClassName:
      "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300",
  },
  stopped: {
    dotClassName: "bg-slate-400",
    labelKey: "status.stopped",
    pillClassName:
      "border-slate-200 bg-slate-50 text-slate-700 dark:border-slate-800 dark:bg-slate-900/40 dark:text-slate-300",
  },
  failed: {
    dotClassName: "bg-red-500",
    labelKey: "status.failed",
    pillClassName:
      "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300",
  },
}

// Rule progress + found-issue count shown inline while processing.
const ProcessingPillDetail = () => {
  const t = useTranslations("review")
  const { analysisResult } = useReviewData()
  const progress = analysisResult?.progress
  const count = analysisResult?.result?.length ?? 0

  return (
    <>
      {progress != null ? ` · ${progress.rules_completed}/${progress.rules_total}` : null}
      {count > 0 ? ` · ${t("foundCount", { count })}` : null}
    </>
  )
}

const StatusPill = () => {
  const t = useTranslations("review")
  const { analysisResult } = useReviewData()
  const status = analysisResult?.status

  if (status == null || status === "completed") return null

  // eslint-disable-next-line security/detect-object-injection -- status is a typed ReviewTaskStatus narrowed above
  const config = PILL_CONFIG[status]

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${config.pillClassName}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${config.dotClassName}`} />
      {t(config.labelKey)}
      {status === "processing" ? <ProcessingPillDetail /> : null}
    </span>
  )
}

// Inline error message under header subtitle (only for `failed`)
const HeaderErrorMessage = () => {
  const t = useTranslations("review")
  const { analysisResult } = useReviewData()
  if (analysisResult?.status !== "failed") return null
  const message = analysisResult.error_message ?? t("unknownError")
  return (
    <p className="mt-1 flex items-start gap-1.5 text-sm text-red-600 dark:text-red-400">
      <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
      <span className="line-clamp-2">{message}</span>
    </p>
  )
}

// ─── Viewport-edge processing glow ────────────────────────────────────────────

const ProcessingGlow = () => (
  <div aria-hidden="true" className="pointer-events-none fixed inset-0 z-50 overflow-hidden">
    <BorderBeam borderWidth={2} colorFrom="#3b82f6" colorTo="#a855f7" duration={8} size={350} />
    <BorderBeam
      reverse
      borderWidth={2}
      colorFrom="#3b82f6"
      colorTo="#a855f7"
      delay={4}
      duration={8}
      size={350}
    />
  </div>
)

// ─── Layout ──────────────────────────────────────────────────────────────────

const ReviewPageLayout = ({
  children,
  isProcessing = false,
}: {
  children: React.ReactNode
  isProcessing?: boolean
}) => {
  const { thesis, analysisResult } = useReviewData()
  const { actions, status } = useReviewActions()

  return (
    <>
      {isProcessing ? <ProcessingGlow /> : null}
      <div className="container mx-auto max-w-7xl space-y-6 px-4 py-8">
        <ReviewPageHeader
          statusPill={<StatusPill />}
          subtitle={<HeaderErrorMessage />}
          thesis={thesis}
        >
          <HeaderActions
            isDeleting={status.isDeleting}
            isPausing={status.isPausing}
            isStopping={status.isStopping}
            isTriggering={status.isTriggering}
            status={analysisResult?.status ?? null}
            onBack={actions.onBack}
            onDelete={actions.onDelete}
            onPause={actions.onPause}
            onStop={actions.onStop}
            onTrigger={actions.onTrigger}
          />
        </ReviewPageHeader>
        {children}
      </div>
    </>
  )
}

// ─── Loading (before context is ready) ───────────────────────────────────────

export const LoadingState = ({ thesis }: { thesis: Thesis | null | undefined }) => (
  <div className="container mx-auto max-w-7xl space-y-6 px-4 py-8">
    <ReviewPageHeader thesis={thesis} />
    <div className="flex min-h-[400px] items-center justify-center">
      <Loader2 className="h-12 w-12 animate-spin text-muted-foreground" />
    </div>
  </div>
)

// ─── Empty results panel (right column when no issues yet) ───────────────────

const EMPTY_PANEL_CONFIG: Record<
  ReviewTaskStatus,
  { icon: React.ReactNode; titleKey: string; descriptionKey: string }
> = {
  pending: {
    icon: <Hourglass className="mx-auto mb-3 h-12 w-12 text-muted-foreground" />,
    titleKey: "status.queued",
    descriptionKey: "emptyPendingDescription",
  },
  processing: {
    icon: <Loader2 className="mx-auto mb-3 h-12 w-12 animate-spin text-blue-500" />,
    titleKey: "emptyProcessingTitle",
    descriptionKey: "emptyProcessingDescription",
  },
  completed: {
    icon: <CheckCircle2 className="mx-auto mb-3 h-12 w-12 text-green-500" />,
    titleKey: "noIssuesTitle",
    descriptionKey: "noIssuesDescription",
  },
  paused: {
    icon: <PauseCircle className="mx-auto mb-3 h-12 w-12 text-amber-500" />,
    titleKey: "status.paused",
    descriptionKey: "emptyPausedDescription",
  },
  stopped: {
    icon: <CircleOff className="mx-auto mb-3 h-12 w-12 text-muted-foreground" />,
    titleKey: "status.stopped",
    descriptionKey: "emptyStoppedDescription",
  },
  failed: {
    icon: <AlertCircle className="mx-auto mb-3 h-12 w-12 text-red-500" />,
    titleKey: "status.failed",
    descriptionKey: "emptyFailedDescription",
  },
}

const EmptyResultsPanel = ({ status }: { status: ReviewTaskStatus }) => {
  const t = useTranslations("review")
  // eslint-disable-next-line security/detect-object-injection -- status is a typed ReviewTaskStatus
  const config = EMPTY_PANEL_CONFIG[status]
  return (
    <div className="flex min-h-[300px] items-center justify-center rounded-lg border border-dashed">
      <div className="max-w-md p-6 text-center">
        {config.icon}
        <h3 className="mb-2 text-xl font-semibold">{t(config.titleKey)}</h3>
        <p className="text-muted-foreground">{t(config.descriptionKey)}</p>
      </div>
    </div>
  )
}

// ─── Results section ──────────────────────────────────────────────────────────

const ResultsSection = () => {
  const tToasts = useTranslations("toasts")
  const { thesis, analysisResult } = useReviewData()
  const { filterState, setFilterState, expandedAccordions, setExpandedAccordions } =
    useReviewUIState()

  const mistakes = useMemo(() => analysisResult?.result ?? [], [analysisResult])

  const allRuleTypes = useMemo(
    () => Array.from(new Set(mistakes.map((m) => m.rule_type))),
    [mistakes]
  )

  const chartData = useMemo(() => calculateRuleTypeDistribution(mistakes), [mistakes])

  const stats = useMemo<ReviewStats>(() => {
    const totalMistakes = mistakes.length
    const uniqueRuleTypes = new Set(mistakes.map((m) => m.rule_type)).size
    const sortedChartData = [...chartData].sort((a, b) => b.value - a.value)
    const topRuleTypes = sortedChartData
      .slice(0, TOP_RULE_TYPES_COUNT)
      .map((d) => ({ name: d.name, count: d.value }))
    const averagePerType = uniqueRuleTypes > 0 ? (totalMistakes / uniqueRuleTypes).toFixed(1) : "0"
    return { totalMistakes, uniqueRuleTypes, topRuleTypes, averagePerType }
  }, [mistakes, chartData])

  const filteredMistakes = useMemo(() => {
    let filtered = mistakes
    if (filterState.selectedRuleTypes.length > 0) {
      filtered = filtered.filter((m) => filterState.selectedRuleTypes.includes(m.rule_type))
    }
    if (filterState.searchQuery !== "") {
      const query = filterState.searchQuery.toLowerCase()
      filtered = filtered.filter(
        (m) =>
          m.explanation.toLowerCase().includes(query) ||
          m.suggestion.toLowerCase().includes(query) ||
          m.location.toLowerCase().includes(query) ||
          m.rule_type.toLowerCase().includes(query)
      )
    }
    return filtered
  }, [mistakes, filterState.selectedRuleTypes, filterState.searchQuery])

  const handleCardClick = useCallback(
    (action: string) => {
      if (action === "show-all") {
        setFilterState((prev) => ({ ...prev, selectedRuleTypes: [], searchQuery: "" }))
      } else if (action === "top-3") {
        const top3 = [...chartData]
          .sort((a, b) => b.value - a.value)
          .slice(0, TOP_RULE_TYPES_COUNT)
          .map((d) => d.name)
        setFilterState((prev) => ({ ...prev, selectedRuleTypes: top3 }))
      }
    },
    [chartData, setFilterState]
  )

  const handleBarClick = useCallback(
    (ruleType: string) => {
      setFilterState((prev) => {
        const current = prev.selectedRuleTypes
        return current.includes(ruleType)
          ? { ...prev, selectedRuleTypes: current.filter((t) => t !== ruleType) }
          : { ...prev, selectedRuleTypes: [...current, ruleType] }
      })
    },
    [setFilterState]
  )

  const handleExpandAll = useCallback(() => {
    setExpandedAccordions(Array.from(new Set(filteredMistakes.map((m) => m.rule_type))))
  }, [filteredMistakes, setExpandedAccordions])

  const handleCollapseAll = useCallback(() => setExpandedAccordions([]), [setExpandedAccordions])
  const handleExport = useCallback(() => {
    exportToXLSX(filteredMistakes, thesis?.title, {
      exportSuccess: tToasts("exportSuccess"),
      exportFailed: tToasts("exportFailed"),
    }).catch(() => {
      // export failures are surfaced via the toast passed into exportToXLSX
    })
  }, [filteredMistakes, thesis?.title, tToasts])
  const handleClearFilters = useCallback(
    () => setFilterState((prev) => ({ ...prev, selectedRuleTypes: [], searchQuery: "" })),
    [setFilterState]
  )

  const status = analysisResult?.status ?? null

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
      <div className="space-y-6 lg:col-span-2">
        <StatisticsCards
          progress={analysisResult?.progress ?? null}
          stats={stats}
          status={status}
          usage={analysisResult?.usage ?? null}
          onCardClick={handleCardClick}
        />
        <InteractiveBarChart
          data={chartData}
          selectedTypes={filterState.selectedRuleTypes}
          onBarClick={handleBarClick}
        />
      </div>
      <div className="space-y-6 lg:col-span-3">
        {mistakes.length > 0 ? (
          <>
            <FilterControls
              allRuleTypes={allRuleTypes}
              filteredCount={filteredMistakes.length}
              searchQuery={filterState.searchQuery}
              selectedTypes={filterState.selectedRuleTypes}
              sortBy={filterState.sortBy}
              totalCount={mistakes.length}
              onClearFilters={handleClearFilters}
              onCollapseAll={handleCollapseAll}
              onExpandAll={handleExpandAll}
              onExport={handleExport}
              onSearch={(query) => setFilterState((prev) => ({ ...prev, searchQuery: query }))}
              onSort={(sort) => setFilterState((prev) => ({ ...prev, sortBy: sort }))}
              onSelectTypes={(types) =>
                setFilterState((prev) => ({ ...prev, selectedRuleTypes: types }))
              }
            />
            <MistakesByRuleType
              expandedValues={expandedAccordions}
              mistakes={filteredMistakes}
              sortBy={filterState.sortBy}
              onExpandedChange={setExpandedAccordions}
            />
          </>
        ) : (
          <EmptyResultsPanel status={status ?? "pending"} />
        )}
      </div>
    </div>
  )
}

// ─── Unified content component ────────────────────────────────────────────────

export const ReviewContent = () => {
  const t = useTranslations("review")
  const { analysisResult } = useReviewData()
  const isProcessing = analysisResult?.status === "processing"

  if (analysisResult == null) {
    return (
      <ReviewPageLayout>
        <div className="flex min-h-[400px] items-center justify-center">
          <div className="max-w-md text-center">
            <FileSearch className="mx-auto mb-3 h-12 w-12 text-muted-foreground" />
            <h3 className="mb-2 text-xl font-semibold">{t("noAnalysisTitle")}</h3>
            <p className="text-muted-foreground">{t("noAnalysisDescription")}</p>
          </div>
        </div>
      </ReviewPageLayout>
    )
  }

  // Fixed layout: once an analysis exists, statistics/progress/cost stay
  // visible in every status so users can track rule progress and spend even
  // before (or without) any issue being found.
  return (
    <ReviewPageLayout isProcessing={isProcessing}>
      <ResultsSection />
    </ReviewPageLayout>
  )
}
