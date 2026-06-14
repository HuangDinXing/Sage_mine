import { useMemo, useCallback } from "react"

import type { ThesisMistake, FilterState } from "@/types/analysis"

interface UseAnalysisFiltersOptions {
  mistakes: ThesisMistake[]
  filterState: FilterState
  onFilterStateChange: (state: FilterState) => void
}

interface UseAnalysisFiltersReturn {
  allRuleTypes: string[]
  filteredMistakes: ThesisMistake[]
  handleSelectTypes: (types: string[]) => void
  handleSearch: (query: string) => void
  handleSort: (sortBy: FilterState["sortBy"]) => void
  handleClearFilters: () => void
}

export const useAnalysisFilters = ({
  mistakes,
  filterState,
  onFilterStateChange,
}: UseAnalysisFiltersOptions): UseAnalysisFiltersReturn => {
  const allRuleTypes = useMemo(
    () => Array.from(new Set(mistakes.map((m) => m.rule_type))),
    [mistakes]
  )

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

  const handleSelectTypes = useCallback(
    (types: string[]) => {
      onFilterStateChange({ ...filterState, selectedRuleTypes: types })
    },
    [filterState, onFilterStateChange]
  )

  const handleSearch = useCallback(
    (query: string) => {
      onFilterStateChange({ ...filterState, searchQuery: query })
    },
    [filterState, onFilterStateChange]
  )

  const handleSort = useCallback(
    (sortBy: FilterState["sortBy"]) => {
      onFilterStateChange({ ...filterState, sortBy })
    },
    [filterState, onFilterStateChange]
  )

  const handleClearFilters = useCallback(() => {
    onFilterStateChange({
      selectedRuleTypes: [],
      searchQuery: "",
      sortBy: "count",
    })
  }, [onFilterStateChange])

  return {
    allRuleTypes,
    filteredMistakes,
    handleSelectTypes,
    handleSearch,
    handleSort,
    handleClearFilters,
  }
}
