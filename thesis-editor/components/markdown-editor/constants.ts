export const EDITOR_CONSTANTS = {
  MODE_CHANGE_DELAY: 300,
  TAB_CHANGE_DELAY: 300,
  CURSOR_POSITION_DELAY: 0,
} as const

export const MARKDOWN_SHORTCUTS = {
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

export const MARKDOWN_FORMATS = {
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
