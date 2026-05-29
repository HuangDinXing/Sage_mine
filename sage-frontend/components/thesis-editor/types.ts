import type { Thesis } from "@/types"

export type LeftSideTab =
  | "editor"
  | "thesis-info"
  | "metadata"
  | "authors"
  | "keywords"
  | "references"
  | "settings"
  | "images"
  | "optimize"
export type RightSideTab = "preview" | "docx" | "chat"

export interface ThesisEditorState {
  activeTab: RightSideTab
  editorMode: LeftSideTab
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

export interface ContentFormat {
  prefix: string
  suffix?: string
}

export interface FileImportResult {
  success: boolean
  content?: string
  error?: string
}

export interface ManagedImage {
  id: string
  src: string
  alt: string
  type: "upload" | "url" | "ai"
  timestamp: number
}

export interface ContentStats {
  lines: number
  words: number
  characters: number
  charactersNoSpaces: number
}

export interface EditorComponentProps {
  content: string
  onContentChange: (content: string) => void
  textareaRef?: React.RefObject<HTMLTextAreaElement>
}

export interface PreviewComponentProps {
  thesis: Thesis
  content: string
  activeTab: RightSideTab
}
