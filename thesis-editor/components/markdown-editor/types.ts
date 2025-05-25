import type { EditorMode, PreviewTab } from "@/config/app-config"

export interface MarkdownEditorState {
  activeTab: PreviewTab
  editorMode: EditorMode
  isChangingMode: boolean
  isChangingTab: boolean
  isAiOptimizeMode: boolean
}

export interface KeyboardShortcutConfig {
  key: string
  ctrlKey?: boolean
  metaKey?: boolean
  shiftKey?: boolean
  preventDefault?: boolean
}

export interface MarkdownFormat {
  prefix: string
  suffix?: string
}

export interface FileImportResult {
  success: boolean
  content?: string
  error?: string
}
