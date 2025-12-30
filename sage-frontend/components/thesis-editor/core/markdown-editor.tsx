"use client"

import { useRef } from "react"

import type { CodeMirrorEditorRef } from "@/components/thesis-editor/core/code-mirror-editor"
import { CodeMirrorEditor } from "@/components/thesis-editor/core/code-mirror-editor"
import { EditorToolbar } from "@/components/thesis-editor/core/editor-toolbar"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export const MarkdownEditor = () => {
  const { currentThesis, updateContent, handleSave, isLoading } = useThesisDataContext()
  const editorRef = useRef<CodeMirrorEditorRef>(null)

  const content = currentThesis?.content ?? ""

  return (
    <div className="flex h-full flex-1 flex-col">
      <EditorToolbar editorRef={editorRef.current} />
      <CodeMirrorEditor
        ref={editorRef}
        className="flex-1 overflow-auto"
        content={content}
        isLoading={isLoading}
        onChange={updateContent}
        onSave={handleSave}
      />
    </div>
  )
}
