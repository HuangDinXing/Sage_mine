"use client"

import { useEffect, useRef } from "react"

import { useTranslations } from "next-intl"

import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable"
import { ChatPreview } from "@/features/thesis-editor/components/chat/chat-preview"
import { MarkdownEditor } from "@/features/thesis-editor/components/core/markdown-editor"
import { DocxPreview } from "@/features/thesis-editor/components/file/docx-preview"
import { TopBar } from "@/features/thesis-editor/components/layout/top-bar"
import { MetadataPane } from "@/features/thesis-editor/components/panels/metadata-pane"
import { ThesisPreview } from "@/features/thesis-editor/components/preview"
import {
  ThesisEditorProvider,
  useThesisDataContext,
} from "@/features/thesis-editor/components/providers"
import { ErrorState, LoadingState, TabTransition } from "@/features/thesis-editor/components/shared"
import type { EditorPane, SideView } from "@/features/thesis-editor/components/types"
import { ChatProvider } from "@/features/thesis-editor/hooks/chat/use-chat"
import { useEditorTabs } from "@/features/thesis-editor/hooks/thesis/use-editor-tabs"
import { useSidePanelSlide } from "@/features/thesis-editor/hooks/thesis/use-side-panel-slide"
import { useGlobalSave } from "@/hooks/use-global-save"
import { useIsMobile } from "@/hooks/use-mobile"
import type { Thesis } from "@/types"

import type { ImperativePanelHandle } from "react-resizable-panels"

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

  // Inset-style shell: the top bar sits on the muted (bg-sidebar) inset and each
  // workspace panel is a rounded card separated by gaps instead of dividers.
  // Navigation lives in the shared AppSidebar rail (see app/thesis/[id]/page).
  return (
    <div className="flex h-full min-h-0 flex-col">
      <TopBar />

      <div className="flex min-h-0 flex-1 p-2 pt-0">
        <Workspace isMobile={isMobile} pane={pane} sideView={sideView} thesis={thesis} />
      </div>
    </div>
  )
}

interface WorkspaceProps {
  thesis: Thesis
  sideView: SideView
  pane: EditorPane
  isMobile: boolean
}

// Initial split (percent of group width); only read on first render — drag and
// collapse/expand own the sizing after that.
const SPLIT_EVEN = 50
const EDITOR_FULL = 100

function Workspace({ thesis, sideView, pane, isMobile }: WorkspaceProps) {
  const isPanelOpen = sideView !== "off"
  const showEditor = pane === "editor"
  const sidePanelRef = useRef<ImperativePanelHandle>(null)
  const { cardRef, slideWidth } = useSidePanelSlide(sideView)

  // The side panel stays mounted and collapses to zero width (not unmounts) so
  // toggling it animates (see .editor-panels in globals.css); driven by sideView.
  useEffect(() => {
    const panel = sidePanelRef.current
    if (!panel) return
    if (sideView === "off") {
      if (!panel.isCollapsed()) panel.collapse()
    } else if (panel.isCollapsed()) {
      panel.expand()
    }
  }, [sideView])

  const editorPane = (
    <>
      {/* The markdown editor stays mounted across pane/view switches (hidden
          via CSS) so CodeMirror keeps its undo history and scroll position. */}
      <div className={showEditor ? "h-full" : "hidden"}>
        <MarkdownEditor />
      </div>
      <TabTransition className="h-full" transitionKey={pane}>
        {pane !== "editor" ? <MetadataPane pane={pane} /> : null}
      </TabTransition>
    </>
  )

  // On small screens there is no split view: the side view, when active,
  // takes over the whole writing surface and the "edit" tab switches back.
  const panelCardClass = "h-full overflow-hidden rounded-xl bg-background"

  if (isMobile) {
    return (
      <div className={`min-w-0 flex-1 ${panelCardClass}`}>
        {isPanelOpen ? (
          <TabTransition className="h-full overflow-hidden" transitionKey={sideView}>
            <SideViewContent thesis={thesis} view={sideView} />
          </TabTransition>
        ) : (
          editorPane
        )}
      </div>
    )
  }

  return (
    <ResizablePanelGroup className="editor-panels min-w-0 flex-1" direction="horizontal">
      <ResizablePanel
        defaultSize={isPanelOpen ? SPLIT_EVEN : EDITOR_FULL}
        id="editor"
        minSize={30}
        order={1}
      >
        <div className={panelCardClass}>{editorPane}</div>
      </ResizablePanel>

      <ResizableHandle
        className={`bg-transparent transition-[width] duration-200 ease-out ${
          isPanelOpen ? "w-2" : "pointer-events-none w-0"
        }`}
      />
      {/* Mounted + collapsible so off/on animates; SideViewContent is null for
          "off", so nothing heavy lingers. */}
      <ResizablePanel
        ref={sidePanelRef}
        collapsible
        collapsedSize={0}
        defaultSize={isPanelOpen ? SPLIT_EVEN : 0}
        id="side-view"
        minSize={25}
        order={2}
      >
        <div ref={cardRef} className={panelCardClass}>
          {/* Width pinned during the slide (see useSidePanelSlide); auto at rest. */}
          <div className="h-full" style={{ width: slideWidth }}>
            <TabTransition className="h-full" transitionKey={sideView}>
              <SideViewContent thesis={thesis} view={sideView} />
            </TabTransition>
          </div>
        </div>
      </ResizablePanel>
    </ResizablePanelGroup>
  )
}
