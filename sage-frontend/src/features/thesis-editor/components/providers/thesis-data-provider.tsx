"use client"

import { createContext, useContext } from "react"

import { useThesis } from "@/features/thesis-editor/hooks/thesis/use-thesis"

const ThesisDataContext = createContext<ReturnType<typeof useThesis> | null>(null)

interface ThesisDataProviderProps {
  thesisId?: string
  children: React.ReactNode
}

export function ThesisDataProvider({ thesisId, children }: ThesisDataProviderProps) {
  const thesisOperations = useThesis({ thesisId, autoSave: true })

  return <ThesisDataContext.Provider value={thesisOperations}>{children}</ThesisDataContext.Provider>
}

export function useThesisDataContext() {
  const context = useContext(ThesisDataContext)

  if (context === null) {
    throw new Error("useThesisDataContext must be used within a ThesisDataProvider.")
  }

  return context
}

export { ThesisDataContext }
