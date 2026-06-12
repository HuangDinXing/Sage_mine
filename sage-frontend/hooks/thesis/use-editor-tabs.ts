"use client"

import { parseAsStringLiteral, useQueryState } from "nuqs"

import type { EditorPane, SideView } from "@/components/thesis-editor/types"
import { EDITOR_PANES, SIDE_VIEWS } from "@/components/thesis-editor/types"

// Editor view state lives in the URL so reloads keep the current layout and
// links like "?view=docx" can be shared. Defaults are omitted from the URL.
export function useEditorTabs() {
  const [sideView, setSideView] = useQueryState<SideView>(
    "view",
    parseAsStringLiteral(SIDE_VIEWS).withDefault("preview")
  )
  const [pane, setPane] = useQueryState<EditorPane>(
    "pane",
    parseAsStringLiteral(EDITOR_PANES).withDefault("editor")
  )

  return { sideView, setSideView, pane, setPane }
}
