"use client"

import { createContext, useCallback, useContext, useMemo, useState } from "react"
import type { ReactNode } from "react"

import type { ReviewActions, ReviewStatus, ReviewTaskResult, FilterState } from "@/types/review"
import type { Thesis } from "@/types/thesis"

interface ReviewDataContextValue {
  thesis?: Thesis | null
  analysisResult?: ReviewTaskResult | null
  isLoading: boolean
}

const ReviewDataContext = createContext<ReviewDataContextValue | null>(null)

interface ReviewActionsContextValue {
  actions: ReviewActions
  status: ReviewStatus
}

const ReviewActionsContext = createContext<ReviewActionsContextValue | null>(null)

interface ReviewUIStateContextValue {
  filterState: FilterState
  expandedAccordions: string[]
  setFilterState: React.Dispatch<React.SetStateAction<FilterState>>
  setExpandedAccordions: React.Dispatch<React.SetStateAction<string[]>>
  resetFilters: () => void
}

const ReviewUIStateContext = createContext<ReviewUIStateContextValue | null>(null)

interface ReviewProviderProps {
  children: ReactNode
  thesis?: Thesis | null
  analysisResult?: ReviewTaskResult | null
  isLoading?: boolean
  actions: ReviewActions
  status: ReviewStatus
}

export const ReviewProvider = ({
  children,
  thesis,
  analysisResult,
  isLoading = false,
  actions,
  status,
}: ReviewProviderProps) => {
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

  const dataValue = useMemo<ReviewDataContextValue>(
    () => ({ thesis, analysisResult, isLoading }),
    [thesis, analysisResult, isLoading]
  )
  const actionsValue = useMemo<ReviewActionsContextValue>(
    () => ({ actions, status }),
    [actions, status]
  )
  const uiStateValue = useMemo<ReviewUIStateContextValue>(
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
    <ReviewDataContext.Provider value={dataValue}>
      <ReviewActionsContext.Provider value={actionsValue}>
        <ReviewUIStateContext.Provider value={uiStateValue}>
          {children}
        </ReviewUIStateContext.Provider>
      </ReviewActionsContext.Provider>
    </ReviewDataContext.Provider>
  )
}

export const useReviewData = (): ReviewDataContextValue => {
  const context = useContext(ReviewDataContext)
  if (context === null) {
    throw new Error("useReviewData must be used within ReviewProvider")
  }
  return context
}

export const useReviewActions = (): ReviewActionsContextValue => {
  const context = useContext(ReviewActionsContext)
  if (context === null) {
    throw new Error("useReviewActions must be used within ReviewProvider")
  }
  return context
}

export const useReviewUIState = (): ReviewUIStateContextValue => {
  const context = useContext(ReviewUIStateContext)
  if (context === null) {
    throw new Error("useReviewUIState must be used within ReviewProvider")
  }
  return context
}
