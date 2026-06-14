import { useMemo, useCallback } from "react"

import { calculateRuleTypeDistribution } from "@/features/review/components/analysis-utils"
import type { ThesisMistake, AnalysisStats, ChartDataItem } from "@/types/analysis"

const TOP_RULE_TYPES_COUNT = 3

interface UseAnalysisStatsReturn {
  chartData: ChartDataItem[]
  stats: AnalysisStats
  handleCardClick: (
    action: string,
    onSelectTypes: (types: string[]) => void,
    onClearFilters: () => void
  ) => void
}

export const useAnalysisStats = (mistakes: ThesisMistake[]): UseAnalysisStatsReturn => {
  const chartData = useMemo(() => calculateRuleTypeDistribution(mistakes), [mistakes])

  const stats: AnalysisStats = useMemo(() => {
    const totalMistakes = mistakes.length
    const uniqueRuleTypes = new Set(mistakes.map((m) => m.rule_type)).size
    const sortedChartData = [...chartData].sort((a, b) => b.value - a.value)
    const topRuleTypes = sortedChartData
      .slice(0, TOP_RULE_TYPES_COUNT)
      .map((d) => ({ name: d.name, count: d.value }))
    const averagePerType = uniqueRuleTypes > 0 ? (totalMistakes / uniqueRuleTypes).toFixed(1) : "0"

    return {
      totalMistakes,
      uniqueRuleTypes,
      topRuleTypes,
      averagePerType,
    }
  }, [mistakes, chartData])

  const handleCardClick = useCallback(
    (action: string, onSelectTypes: (types: string[]) => void, onClearFilters: () => void) => {
      if (action === "show-all") {
        onClearFilters()
      } else if (action === "top-3") {
        const top3Types = [...chartData]
          .sort((a, b) => b.value - a.value)
          .slice(0, TOP_RULE_TYPES_COUNT)
          .map((d) => d.name)
        onSelectTypes(top3Types)
      }
    },
    [chartData]
  )

  return { chartData, stats, handleCardClick }
}
