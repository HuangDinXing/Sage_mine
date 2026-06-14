"use client"

import { parseAsStringLiteral, useQueryState } from "nuqs"

import type { EditorPane, SideView } from "@/features/thesis-editor/components/types"
import { EDITOR_PANES, SIDE_VIEWS } from "@/features/thesis-editor/components/types"
import { useIsMobile } from "@/hooks/use-mobile"

// Editor view state lives in the URL so reloads keep the current layout and
// links like "?view=docx" can be shared. When the URL omits the view, the
// default depends on screen size: desktop opens the side-by-side preview,
// while mobile (which has no split view) lands on the editor itself. An
// explicit ?view= in the URL is always honored, on both screen sizes.
export function useEditorTabs() {
  const isMobile = useIsMobile()
  const [viewParam, setSideView] = useQueryState("view", parseAsStringLiteral(SIDE_VIEWS))
  const [pane, setPane] = useQueryState<EditorPane>(
    "pane",
    parseAsStringLiteral(EDITOR_PANES).withDefault("editor")
  )

  const sideView: SideView = viewParam ?? (isMobile ? "off" : "preview")

  return { sideView, setSideView, pane, setPane }
}
