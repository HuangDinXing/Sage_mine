import type { Thesis } from "@/types"

// Right-hand panel views; "off" collapses the panel entirely.
export const SIDE_VIEWS = ["preview", "docx", "chat", "off"] as const
export type SideView = (typeof SIDE_VIEWS)[number]

export const isSideView = (value: string): value is SideView =>
  (SIDE_VIEWS as readonly string[]).includes(value)

// What the main (left) pane shows: the markdown editor or one of the
// thesis-property forms, switched from the icon rail.
export const EDITOR_PANES = ["editor", "info", "references", "images", "output"] as const
export type EditorPane = (typeof EDITOR_PANES)[number]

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
  activeTab: SideView
}
