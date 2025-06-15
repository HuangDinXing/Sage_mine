// Types
export interface ManagedImage {
  id: string
  src: string
  alt: string
  type: "upload" | "url" | "ai"
  timestamp: Date
}

export type LeftSideTab = "editor" | "metadata" | "images" | "optimize"
export type RightSideTab = "preview" | "docx" | "chat"

export const EDITOR_CONSTANTS = {
  MODE_CHANGE_DELAY: 300,
  TAB_CHANGE_DELAY: 300,
  CURSOR_POSITION_DELAY: 0,
} as const

export const EDITOR_SHORTCUTS = {
  SAVE: "s",
  UNDO: "z",
  REDO: "y",
  BOLD: "b",
  ITALIC: "i",
  HEADING_1: "1",
  HEADING_2: "2",
  HEADING_3: "3",
  LINK: "k",
  LIST: "l",
  BLOCKQUOTE: ">",
  CODE: "`",
  HELP: "/",
} as const

export const CONTENT_FORMATS = {
  BOLD: { prefix: "**", suffix: "**" },
  ITALIC: { prefix: "_", suffix: "_" },
  HEADING_1: { prefix: "# " },
  HEADING_2: { prefix: "## " },
  HEADING_3: { prefix: "### " },
  LINK: { prefix: "[", suffix: "](url)" },
  LIST: { prefix: "- " },
  ORDERED_LIST: { prefix: "1. " },
  BLOCKQUOTE: { prefix: "> " },
  CODE: { prefix: "`", suffix: "`" },
} as const

export const FILE_TYPES = {
  MARKDOWN: ".md,.markdown,.txt",
} as const

// UI related constants
export const UI_CONSTANTS = {
  DEFAULT_PANEL_SIZE: 50,
  MIN_PANEL_SIZE: 20,
  MAX_PANEL_SIZE: 80,
  ANIMATION_DURATION: 200,
  AUTOSAVE_DELAY: 2000,
  PERFORMANCE_THROTTLE: 100,
} as const

// Content limits
export const CONTENT_LIMITS = {
  MAX_CONTENT_LENGTH: 1000000,
  MAX_IMAGE_SIZE: 10 * 1024 * 1024, // 10MB
  MAX_IMAGES_COUNT: 50,
} as const

// Error messages
export const ERROR_MESSAGES = {
  CONTENT_TOO_LONG: "Content exceeds maximum length limit",
  INVALID_IMAGE_FORMAT: "Invalid image format",
  SAVE_FAILED: "Failed to save thesis",
  LOAD_FAILED: "Failed to load thesis",
  AI_OPTIMIZE_FAILED: "AI optimization failed",
} as const

// Preview tabs configuration
export const PREVIEW_TABS = {
  MARKDOWN: "markdown",
  DOCX: "docx",
  CHAT: "chat",
} as const

// Editor modes configuration
export const EDITOR_MODES = {
  EDIT: "edit",
  METADATA: "metadata",
  IMAGES: "images",
} as const
