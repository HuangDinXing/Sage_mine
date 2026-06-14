"use client"

import { createContext, useContext } from "react"

import { useThesis } from "@/features/thesis-editor/hooks/use-thesis"

// Create context for thesis data management
const ThesisDataContext = createContext<ReturnType<typeof useThesis> | null>(null)

// Provider component
interface ThesisDataProviderProps {
  thesisId?: string
  children: React.ReactNode
}

export function ThesisDataProvider({ thesisId, children }: ThesisDataProviderProps) {
  const thesisOperationsHook = useThesis({ thesisId, autoSave: true })

  return (
    <ThesisDataContext.Provider value={thesisOperationsHook}>{children}</ThesisDataContext.Provider>
  )
}

// Custom hook to use the thesis data context
export function useThesisDataContext() {
  const context = useContext(ThesisDataContext)

  if (!context) {
    throw new Error(
      "useThesisDataContext must be used within a ThesisDataProvider. " +
        "Make sure you have wrapped your component with <ThesisDataProvider>."
    )
  }

  return context
}

// Export the context for advanced use cases (like testing)
export { ThesisDataContext }
