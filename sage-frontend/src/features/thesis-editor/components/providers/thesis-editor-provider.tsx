"use client"

import { ThesisDataProvider } from "@/features/thesis-editor/components/providers/thesis-data-provider"
import { ChatProvider } from "@/features/thesis-editor/hooks/chat/use-chat"

// Composes the editor-wide providers: the chat (SSE agent session) wraps the
// thesis data context (query-cache-backed model + autosave).
interface ThesisEditorProviderProps {
  thesisId?: string
  children: React.ReactNode
}

export const ThesisEditorProvider = ({ thesisId, children }: ThesisEditorProviderProps) => (
  <ChatProvider>
    <ThesisDataProvider thesisId={thesisId}>{children}</ThesisDataProvider>
  </ChatProvider>
)
