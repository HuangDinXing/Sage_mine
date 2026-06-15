"use client"

import { useTranslations } from "next-intl"

import { ImageManagement } from "@/features/thesis-editor/components/image/image-management"
import { InfoPane } from "@/features/thesis-editor/components/panels/info-pane"
import { OutputPane } from "@/features/thesis-editor/components/panels/output-pane"
import { ReferencesPane } from "@/features/thesis-editor/components/panels/references-pane"
import type { EditorPane } from "@/features/thesis-editor/components/types"

type FormPane = Exclude<EditorPane, "editor">

// Resolved with t() in the thesisEditor.shared namespace
const PANE_TEXT = new Map<FormPane, { titleKey: string; descriptionKey: string }>([
  ["info", { titleKey: "tabInfo", descriptionKey: "paneInfoDescription" }],
  ["references", { titleKey: "tabReferences", descriptionKey: "paneReferencesDescription" }],
  ["images", { titleKey: "tabImages", descriptionKey: "paneImagesDescription" }],
  ["output", { titleKey: "tabOutput", descriptionKey: "paneOutputDescription" }],
])

const PaneForm = ({ pane }: { pane: FormPane }) => {
  switch (pane) {
    case "info":
      return <InfoPane />
    case "references":
      return <ReferencesPane />
    case "images":
      return <ImageManagement />
    case "output":
    default:
      return <OutputPane />
  }
}

// Takes over the editor pane when a thesis-property item is selected in the
// icon rail; the editor item in the rail switches back.
export function MetadataPane({ pane }: { pane: FormPane }) {
  const t = useTranslations("thesisEditor.shared")
  const { titleKey, descriptionKey } = PANE_TEXT.get(pane) ?? {
    titleKey: "tabInfo",
    descriptionKey: "paneInfoDescription",
  }

  return (
    <div className="h-full overflow-y-auto">
      <div className="mx-auto max-w-3xl space-y-6 p-6">
        <div className="space-y-1">
          <h2 className="text-lg font-semibold">{t(titleKey)}</h2>
          <p className="text-sm text-muted-foreground">{t(descriptionKey)}</p>
        </div>
        <PaneForm pane={pane} />
      </div>
    </div>
  )
}
