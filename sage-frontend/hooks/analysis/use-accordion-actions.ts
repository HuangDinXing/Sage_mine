import { useCallback } from "react"

import type { ThesisMistake } from "@/types/analysis"
import { handleAnalysisError } from "@/lib/error-handler"
import { exportToCSV } from "@/components/analysis/analysis-utils"

interface UseAccordionActionsOptions {
  expandedAccordions: string[]
  setExpandedAccordions: (values: string[]) => void
}

interface UseAccordionActionsReturn {
  handleExpandAll: (mistakes: ThesisMistake[]) => void
  handleCollapseAll: () => void
  handleExport: (mistakes: ThesisMistake[]) => void
}

export const useAccordionActions = ({
  expandedAccordions,
  setExpandedAccordions,
}: UseAccordionActionsOptions): UseAccordionActionsReturn => {
  const handleExpandAll = useCallback(
    (mistakes: ThesisMistake[]) => {
      const allTypes = Array.from(new Set(mistakes.map(m => m.rule_type)))
      setExpandedAccordions(allTypes)
    },
    [setExpandedAccordions]
  )

  const handleCollapseAll = useCallback(() => {
    setExpandedAccordions([])
  }, [setExpandedAccordions])

  const handleExport = useCallback((mistakes: ThesisMistake[]) => {
    try {
      exportToCSV(mistakes)
    } catch (error) {
      handleAnalysisError(error, "Export CSV")
    }
  }, [])

  return {
    handleExpandAll,
    handleCollapseAll,
    handleExport,
  }
}
