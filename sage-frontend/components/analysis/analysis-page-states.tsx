"use client"

import { useCallback, useMemo } from "react"

import { AlertCircle, CheckCircle2, FileSearch, Loader2 } from "lucide-react"

import {
  useAnalysisActions,
  useAnalysisData,
  useAnalysisUIState,
} from "@/contexts/analysis-context"
import type { Thesis } from "@/types/models"

import { AnalysisStats } from "../../types/analysis"
import { FilterControls } from "./analysis-filters"
import { HeaderActions } from "./analysis-header"
import { MistakesByRuleType } from "./analysis-mistakes-display"
import { InteractiveBarChart, StatisticsCards } from "./analysis-statistics"
import { calculateRuleTypeDistribution, exportToCSV, getStatusInfo } from "./analysis-utils"
import { AnalysisPageHeader } from "./layout/page-header"

// Layout component that wraps all states with consistent header
const AnalysisPageLayout = ({
  children,
  showActions = true,
}: {
  children: React.ReactNode
  showActions?: boolean
}) => {
  const { thesis, analysisResult } = useAnalysisData()
  const { actions, status } = useAnalysisActions()

  return (
    <div className="container mx-auto max-w-7xl space-y-6 px-4 py-8">
      <AnalysisPageHeader thesis={thesis}>
        {showActions && (
          <HeaderActions
            isDeleting={status.isDeleting}
            isTriggering={status.isTriggering}
            status={analysisResult?.status ?? null}
            onDelete={actions.onDelete}
            onTrigger={actions.onTrigger}
            onBack={actions.onBack}
          />
        )}
      </AnalysisPageHeader>
      {children}
    </div>
  )
}

export const LoadingState = ({ thesis }: { thesis: Thesis | null | undefined }) => (
  <div className="container mx-auto max-w-7xl space-y-6 px-4 py-8">
    <AnalysisPageHeader thesis={thesis} />
    <div className="flex min-h-[400px] items-center justify-center">
      <Loader2 className="h-12 w-12 animate-spin text-muted-foreground" />
    </div>
  </div>
)

export const PendingAnalysisState = () => {
  const { analysisResult } = useAnalysisData()

  if (!analysisResult) return null

  const statusInfo = getStatusInfo(analysisResult.status)
  const StatusIcon = statusInfo.icon
  const isPending = analysisResult.status === "pending"
  const isProcessing = analysisResult.status === "processing"
  const isFailed = analysisResult.status === "failed"

  let title = ""
  let description = ""
  const iconColor = statusInfo.color

  if (isPending) {
    title = "Queued"
    description =
      "Your analysis task has been scheduled. The system will automatically start the mistake detection process. Please check back later for results."
  } else if (isProcessing) {
    title = "Analysis in Progress"
    description =
      "The system is performing a comprehensive mistake detection analysis of your thesis, including syntax, formatting, citations, and more. This may take a few minutes."
  } else if (isFailed) {
    title = "Analysis Failed"
    description =
      analysisResult.error_message ??
      "An error occurred during analysis. This may be due to file format issues or temporary system issues. Please try again."
  }

  return (
    <AnalysisPageLayout>
      <div className="flex min-h-[400px] items-center justify-center">
        <div className="max-w-md text-center">
          <StatusIcon
            className={`mx-auto mb-3 h-12 w-12 ${iconColor} ${isProcessing ? "animate-spin" : ""}`}
          />
          <h3 className="mb-2 text-xl font-semibold">{title}</h3>
          <p className="text-muted-foreground">{description}</p>
        </div>
      </div>
    </AnalysisPageLayout>
  )
}

export const NoAnalysisState = () => {
  return (
    <AnalysisPageLayout>
      <div className="flex min-h-[400px] items-center justify-center">
        <div className="max-w-md text-center">
          <FileSearch className="mx-auto mb-3 h-12 w-12 text-muted-foreground" />
          <h3 className="mb-2 text-xl font-semibold">No Analysis Yet</h3>
          <p className="text-muted-foreground">
            Click 'Start Analysis' to begin a comprehensive mistake detection analysis of your
            thesis, including syntax mistakes, formatting issues, citation compliance, and
            structural integrity.
          </p>
        </div>
      </div>
    </AnalysisPageLayout>
  )
}

const EmptyAnalysisState = () => {
  return (
    <AnalysisPageLayout>
      <div className="flex min-h-[400px] items-center justify-center">
        <div className="text-center">
          <CheckCircle2 className="mx-auto mb-3 h-12 w-12 text-green-500" />
          <h3 className="mb-2 text-xl font-semibold">No mistakes found!</h3>
          <p className="text-muted-foreground">Your thesis passed all checks</p>
        </div>
      </div>
    </AnalysisPageLayout>
  )
}

const ErrorAnalysisState = () => {
  return (
    <AnalysisPageLayout>
      <div className="flex min-h-[400px] items-center justify-center">
        <div className="text-center">
          <AlertCircle className="mx-auto mb-3 h-12 w-12 text-muted-foreground" />
          <p className="text-xl font-semibold">Unable to load analysis results</p>
        </div>
      </div>
    </AnalysisPageLayout>
  )
}

export const CompletedAnalysisState = () => {
  const { analysisResult } = useAnalysisData()
  const { filterState, setFilterState, expandedAccordions, setExpandedAccordions } =
    useAnalysisUIState()

  const mistakes = analysisResult?.result || []

  const allRuleTypes = useMemo(
    () => Array.from(new Set(mistakes.map(m => m.rule_type))),
    [mistakes]
  )

  const chartData = useMemo(() => calculateRuleTypeDistribution(mistakes), [mistakes])

  const stats = useMemo<AnalysisStats>(() => {
    const totalMistakes = mistakes.length
    const uniqueRuleTypes = new Set(mistakes.map(m => m.rule_type)).size
    const sortedChartData = [...chartData].sort((a, b) => b.value - a.value)
    const topRuleTypes = sortedChartData.slice(0, 3).map(d => ({ name: d.name, count: d.value }))
    const averagePerType = uniqueRuleTypes > 0 ? (totalMistakes / uniqueRuleTypes).toFixed(1) : "0"

    return {
      totalMistakes,
      uniqueRuleTypes,
      topRuleTypes,
      averagePerType,
    }
  }, [mistakes, chartData])

  const filteredMistakes = useMemo(() => {
    let filtered = mistakes

    if (filterState.selectedRuleTypes.length > 0) {
      filtered = filtered.filter(m => filterState.selectedRuleTypes.includes(m.rule_type))
    }

    if (filterState.searchQuery) {
      const query = filterState.searchQuery.toLowerCase()
      filtered = filtered.filter(
        m =>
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
        setFilterState(prev => ({ ...prev, selectedRuleTypes: [], searchQuery: "" }))
      } else if (action === "top-3") {
        const sortedChartData = [...chartData].sort((a, b) => b.value - a.value)
        const top3Types = sortedChartData.slice(0, 3).map(d => d.name)
        setFilterState(prev => ({ ...prev, selectedRuleTypes: top3Types }))
      }
    },
    [chartData, setFilterState]
  )

  const handleBarClick = useCallback(
    (ruleType: string) => {
      setFilterState(prev => {
        const currentSelected = prev.selectedRuleTypes
        if (currentSelected.includes(ruleType)) {
          return { ...prev, selectedRuleTypes: currentSelected.filter(t => t !== ruleType) }
        }
        return { ...prev, selectedRuleTypes: [...currentSelected, ruleType] }
      })
    },
    [setFilterState]
  )

  const handleExpandAll = useCallback(() => {
    const allTypes = Array.from(new Set(filteredMistakes.map(m => m.rule_type)))
    setExpandedAccordions(allTypes)
  }, [filteredMistakes, setExpandedAccordions])

  const handleCollapseAll = useCallback(() => {
    setExpandedAccordions([])
  }, [setExpandedAccordions])

  const handleExport = useCallback(() => {
    exportToCSV(filteredMistakes)
  }, [filteredMistakes])

  const handleClearFilters = useCallback(() => {
    setFilterState(prev => ({ ...prev, selectedRuleTypes: [], searchQuery: "" }))
  }, [setFilterState])

  if (!analysisResult?.result) {
    return <ErrorAnalysisState />
  }

  if (analysisResult.result.length === 0) {
    return <EmptyAnalysisState />
  }

  return (
    <AnalysisPageLayout>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        <div className="space-y-6 lg:col-span-2">
          <StatisticsCards stats={stats} onCardClick={handleCardClick} />
          <InteractiveBarChart
            data={chartData}
            selectedTypes={filterState.selectedRuleTypes}
            onBarClick={handleBarClick}
          />
        </div>

        <div className="space-y-6 lg:col-span-3">
          <FilterControls
            allRuleTypes={allRuleTypes}
            selectedTypes={filterState.selectedRuleTypes}
            searchQuery={filterState.searchQuery}
            sortBy={filterState.sortBy}
            totalCount={analysisResult.result.length}
            filteredCount={filteredMistakes.length}
            onSelectTypes={types => setFilterState(prev => ({ ...prev, selectedRuleTypes: types }))}
            onSearch={query => setFilterState(prev => ({ ...prev, searchQuery: query }))}
            onSort={sort => setFilterState(prev => ({ ...prev, sortBy: sort }))}
            onClearFilters={handleClearFilters}
            onExpandAll={handleExpandAll}
            onCollapseAll={handleCollapseAll}
            onExport={handleExport}
          />

          <MistakesByRuleType
            mistakes={filteredMistakes}
            sortBy={filterState.sortBy}
            expandedValues={expandedAccordions}
            onExpandedChange={setExpandedAccordions}
          />
        </div>
      </div>
    </AnalysisPageLayout>
  )
}
