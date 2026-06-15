"use client"

import { Save } from "lucide-react"
import Zoom from "react-medium-image-zoom"

import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
import { SaveDiagramDialog } from "@/features/thesis-editor/components/shared/save-diagram-dialog"
import { useMermaidRender } from "@/features/thesis-editor/hooks/markdown/use-mermaid-render"
import { useSaveDiagram } from "@/features/thesis-editor/hooks/markdown/use-save-diagram"

export const MermaidDiagram = ({ source, id }: { source: string; id: string }) => {
  const { svgContent, loading, error, previewRef } = useMermaidRender(source, id)
  const save = useSaveDiagram(svgContent)

  if (loading) {
    return (
      <Skeleton className="h-[500px] w-full max-w-[500px] overflow-hidden rounded border border-gray-200" />
    )
  }

  if (error != null) {
    return <div className="text-red-500">{error}</div>
  }

  return (
    <>
      <div className="relative max-h-[400px] max-w-[500px]">
        <Zoom>
          <div
            // eslint-disable-next-line react/no-danger -- SVG is produced by mermaid from trusted markdown, not raw user HTML
            dangerouslySetInnerHTML={{ __html: svgContent }}
            ref={previewRef}
            className="flex max-h-[400px] max-w-[500px] items-center justify-center overflow-hidden rounded border border-gray-200 bg-white"
            id={id}
          />
        </Zoom>
        <Button
          className="absolute bottom-2 right-2 z-10"
          size="sm"
          variant="outline"
          onClick={() => save.setOpen(true)}
        >
          <Save className="h-4 w-4" />
        </Button>
      </div>

      <SaveDiagramDialog
        form={save.form}
        isCreateLoading={save.isCreateLoading}
        open={save.open}
        onClose={save.close}
        onOpenChange={save.setOpen}
        onSubmit={save.submit}
      />
    </>
  )
}
