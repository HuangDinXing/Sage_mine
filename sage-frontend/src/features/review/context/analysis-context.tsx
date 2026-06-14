"use client"

import { createContext, useCallback, useContext, useState } from "react"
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

  return (
    <AnalysisDataContext.Provider value={{ thesis, analysisResult, isLoading }}>
      <AnalysisActionsContext.Provider value={{ actions, status }}>
        <AnalysisUIStateContext.Provider
          value={{
            filterState,
            expandedAccordions,
            setFilterState,
            setExpandedAccordions,
            resetFilters,
          }}
        >
          {children}
        </AnalysisUIStateContext.Provider>
      </AnalysisActionsContext.Provider>
    </AnalysisDataContext.Provider>
  )
}

export const useAnalysisData = (): AnalysisDataContextValue => {
  const context = useContext(AnalysisDataContext)
  if (!context) {
    throw new Error("useAnalysisData must be used within AnalysisProvider")
  }
  return context
}

export const useAnalysisActions = (): AnalysisActionsContextValue => {
  const context = useContext(AnalysisActionsContext)
  if (!context) {
    throw new Error("useAnalysisActions must be used within AnalysisProvider")
  }
  return context
}

export const useAnalysisUIState = (): AnalysisUIStateContextValue => {
  const context = useContext(AnalysisUIStateContext)
  if (!context) {
    throw new Error("useAnalysisUIState must be used within AnalysisProvider")
  }
  return context
}
