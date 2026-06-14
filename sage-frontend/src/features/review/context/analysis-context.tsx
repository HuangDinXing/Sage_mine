"use client"

import { createContext, useCallback, useContext, useMemo, useState } from "react"
import type { ReactNode } from "react"

import type {
  AnalysisActions,
  AnalysisStatus,
  ReviewTaskResult,
  FilterState,
} from "@/types/analysis"
import type { Thesis } from "@/types/models"

interface AnalysisDataContextValue {
  thesis?: Thesis | null
  analysisResult?: ReviewTaskResult | null
  isLoading: boolean
}

const AnalysisDataContext = createContext<AnalysisDataContextValue | null>(null)

interface AnalysisActionsContextValue {
  actions: AnalysisActions
  status: AnalysisStatus
}

const AnalysisActionsContext = createContext<AnalysisActionsContextValue | null>(null)

interface AnalysisUIStateContextValue {
  filterState: FilterState
  expandedAccordions: string[]
  setFilterState: React.Dispatch<React.SetStateAction<FilterState>>
  setExpandedAccordions: React.Dispatch<React.SetStateAction<string[]>>
  resetFilters: () => void
}

const AnalysisUIStateContext = createContext<AnalysisUIStateContextValue | null>(null)

interface AnalysisProviderProps {
  children: ReactNode
  thesis?: Thesis | null
  analysisResult?: ReviewTaskResult | null
  isLoading?: boolean
  actions: AnalysisActions
  status: AnalysisStatus
}

export const AnalysisProvider = ({
  children,
  thesis,
  analysisResult,
  isLoading = false,
  actions,
  status,
}: AnalysisProviderProps) => {
  const [filterState, setFilterState] = useState<FilterState>({
    selectedRuleTypes: [],
    searchQuery: "",
    sortBy: "count",
  })
  const [expandedAccordions, setExpandedAccordions] = useState<string[]>([])

  const resetFilters = useCallback(() => {
    setFilterState({
      selectedRuleTypes: [],
      searchQuery: "",
      sortBy: "count",
    })
  }, [])

  const dataValue = useMemo<AnalysisDataContextValue>(
    () => ({ thesis, analysisResult, isLoading }),
    [thesis, analysisResult, isLoading]
  )
  const actionsValue = useMemo<AnalysisActionsContextValue>(
    () => ({ actions, status }),
    [actions, status]
  )
  const uiStateValue = useMemo<AnalysisUIStateContextValue>(
    () => ({
      filterState,
      expandedAccordions,
      setFilterState,
      setExpandedAccordions,
      resetFilters,
    }),
    [filterState, expandedAccordions, resetFilters]
  )

  return (
    <AnalysisDataContext.Provider value={dataValue}>
      <AnalysisActionsContext.Provider value={actionsValue}>
        <AnalysisUIStateContext.Provider value={uiStateValue}>
          {children}
        </AnalysisUIStateContext.Provider>
      </AnalysisActionsContext.Provider>
    </AnalysisDataContext.Provider>
  )
}

export const useAnalysisData = (): AnalysisDataContextValue => {
  const context = useContext(AnalysisDataContext)
  if (context === null) {
    throw new Error("useAnalysisData must be used within AnalysisProvider")
  }
  return context
}

export const useAnalysisActions = (): AnalysisActionsContextValue => {
  const context = useContext(AnalysisActionsContext)
  if (context === null) {
    throw new Error("useAnalysisActions must be used within AnalysisProvider")
  }
  return context
}

export const useAnalysisUIState = (): AnalysisUIStateContextValue => {
  const context = useContext(AnalysisUIStateContext)
  if (context === null) {
    throw new Error("useAnalysisUIState must be used within AnalysisProvider")
  }
  return context
}
