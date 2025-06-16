"use client"

import { ThesisDataProvider } from "@/components/thesis-editor/providers/thesis-data-provider"

// Main provider component that combines all individual providers
interface ThesisEditorProviderProps {
  thesisId?: string
  children: React.ReactNode
}

export const ThesisEditorProvider = ({ thesisId, children }: ThesisEditorProviderProps) => (
  <ThesisDataProvider thesisId={thesisId}>{children}</ThesisDataProvider>
)

// Re-export all individual context hooks for easy access
export { useThesisDataContext } from "@/components/thesis-editor/providers/thesis-data-provider"
