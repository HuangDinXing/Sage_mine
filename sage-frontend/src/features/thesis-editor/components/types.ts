// Right-hand panel views; "off" collapses the panel entirely.
export const SIDE_VIEWS = ["preview", "docx", "chat", "off"] as const
export type SideView = (typeof SIDE_VIEWS)[number]

export const isSideView = (value: string): value is SideView =>
  (SIDE_VIEWS as readonly string[]).includes(value)

// What the main (left) pane shows: the markdown editor or one of the
// thesis-property forms, switched from the icon rail.
export const EDITOR_PANES = ["editor", "info", "references", "images", "output"] as const
export type EditorPane = (typeof EDITOR_PANES)[number]
