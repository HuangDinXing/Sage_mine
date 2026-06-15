"use client"

import { useRef } from "react"

import type { CodeMirrorEditorRef } from "@/features/thesis-editor/components/core/code-mirror-editor"
import { CodeMirrorEditor } from "@/features/thesis-editor/components/core/code-mirror-editor"
import { EditorToolbar } from "@/features/thesis-editor/components/core/editor-toolbar"
import { useThesisActions, useThesisData } from "@/features/thesis-editor/components/providers"

export const MarkdownEditor = () => {
  const { currentThesis } = useThesisData()
  const { updateContent, handleSave } = useThesisActions()
  const editorRef = useRef<CodeMirrorEditorRef>(null)

  const content = currentThesis?.content ?? ""
  // references identity is preserved across content edits (mutateThesis spreads
  // the cached thesis), so the memoized toolbar stays put while the user types.
  const references = currentThesis?.references ?? []

  return (
    <div className="flex h-full flex-1 flex-col">
      <EditorToolbar editorRef={editorRef} references={references} />
      <CodeMirrorEditor
        ref={editorRef}
        className="flex-1 overflow-auto"
        content={content}
        // Never lock the editor while a background save is in flight —
        // typing must stay responsive; only the initial load gates rendering
        // (handled by the parent's loading state).
        isLoading={false}
        onChange={updateContent}
        onSave={() => {
          handleSave()
        }}
      />
    </div>
  )
}
