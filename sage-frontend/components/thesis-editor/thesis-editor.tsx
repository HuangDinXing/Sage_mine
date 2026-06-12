"use client"

import { useTranslations } from "next-intl"

import { ChatPreview } from "@/components/thesis-editor/chat/chat-preview"
import { DiffEditor } from "@/components/thesis-editor/core/diff-editor"
import { MarkdownEditor } from "@/components/thesis-editor/core/markdown-editor"
import { DocxPreview } from "@/components/thesis-editor/file/docx-preview"
import { IconRail } from "@/components/thesis-editor/layout/icon-rail"
import { TopBar } from "@/components/thesis-editor/layout/top-bar"
import { MetadataPane } from "@/components/thesis-editor/panels/metadata-pane"
import { ThesisPreview } from "@/components/thesis-editor/preview"
import { ThesisEditorProvider, useThesisDataContext } from "@/components/thesis-editor/providers"
import { ErrorState, LoadingState } from "@/components/thesis-editor/shared"
import type { EditorPane, SideView } from "@/components/thesis-editor/types"
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable"
import { ChatProvider } from "@/hooks/chat/use-chat"
import { useEditorTabs } from "@/hooks/thesis/use-editor-tabs"
import { useGlobalSave } from "@/hooks/use-global-save"
import { useIsMobile } from "@/hooks/use-mobile"
import { useEditorStore } from "@/store"
import type { Thesis } from "@/types"

export const ThesisEditor = ({ thesisId }: { thesisId?: string }) => (
  <ChatProvider>
    <ThesisEditorProvider thesisId={thesisId}>
      <ThesisEditorContent />
    </ThesisEditorProvider>
  </ChatProvider>
)

const SideViewContent = ({ view, thesis }: { view: SideView; thesis: Thesis }) => {
  switch (view) {
    case "preview":
      return <ThesisPreview thesis={thesis} />
    case "docx":
      return <DocxPreview thesis={thesis} />
    case "chat":
      return <ChatPreview thesis={thesis} />
    case "off":
    default:
      return null
  }
}

function ThesisEditorContent() {
  const t = useTranslations("thesisEditor.shared")
  const { thesis, isLoading, error, handleSave } = useThesisDataContext()
  const { sideView, pane } = useEditorTabs()
  const isOptimizing = useEditorStore(state => state.pendingOperations !== null)
  const isMobile = useIsMobile()

  useGlobalSave(
    () => {
      handleSave()
    },
    !isLoading && Boolean(thesis)
  )

  if (isLoading && !thesis) {
    return <LoadingState message={t("loadingThesis")} />
  }

  if (error && !thesis) {
    return <ErrorState error={error} />
  }

  if (!thesis) {
    return <LoadingState message={t("selectThesisToEdit")} />
  }

  // Inset-style shell: the rail and top bar sit on a muted backdrop and each
  // workspace panel is a rounded card separated by gaps instead of dividers.
  return (
    <div className="flex h-full min-h-0 bg-sidebar">
      <IconRail />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />

        <div className="flex min-h-0 flex-1 p-2 pl-0 pt-0">
          <Workspace
            isMobile={isMobile}
            isOptimizing={isOptimizing}
            pane={pane}
            sideView={sideView}
            thesis={thesis}
          />
        </div>
      </div>
    </div>
  )
}

interface WorkspaceProps {
  thesis: Thesis
  sideView: SideView
  pane: EditorPane
  isMobile: boolean
  isOptimizing: boolean
}

function Workspace({ thesis, sideView, pane, isMobile, isOptimizing }: WorkspaceProps) {
  const isPanelOpen = sideView !== "off"
  const showEditor = !isOptimizing && pane === "editor"

  const editorPane = (
    <>
      {/* The markdown editor stays mounted across pane/view switches (hidden
          via CSS) so CodeMirror keeps its undo history and scroll position. */}
      <div className={showEditor ? "h-full" : "hidden"}>
        <MarkdownEditor />
      </div>
      {isOptimizing ? (
        <div className="h-full">
          <DiffEditor />
        </div>
      ) : null}
      {!isOptimizing && pane !== "editor" ? <MetadataPane pane={pane} /> : null}
    </>
  )

  // On small screens there is no split view: the side view, when active,
  // takes over the whole writing surface and the "edit" tab switches back.
  const panelCardClass = "h-full overflow-hidden rounded-xl bg-background shadow-sm"

  if (isMobile) {
    return (
      <div className={`min-w-0 flex-1 ${panelCardClass}`}>
        {isPanelOpen ? (
          <div className="h-full overflow-hidden">
            <SideViewContent thesis={thesis} view={sideView} />
          </div>
        ) : (
          editorPane
        )}
      </div>
    )
  }

  return (
    <ResizablePanelGroup className="min-w-0 flex-1" direction="horizontal">
      <ResizablePanel id="editor" minSize={30} order={1}>
        <div className={panelCardClass}>{editorPane}</div>
      </ResizablePanel>

      {isPanelOpen ? (
        <>
          {/* Transparent handle: the gap between the cards is the divider */}
          <ResizableHandle className="w-2 bg-transparent" />
          <ResizablePanel id="side-view" minSize={25} order={2}>
            <div className={panelCardClass}>
              <SideViewContent thesis={thesis} view={sideView} />
            </div>
          </ResizablePanel>
        </>
      ) : null}
    </ResizablePanelGroup>
  )
}
