"use client"

import { useCallback, useEffect, useMemo, useState } from "react"

import { Download, ExternalLink, RefreshCw, Settings } from "lucide-react"
import { Document, Page, pdfjs } from "react-pdf"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { createApiEndpoint } from "@/lib/api/core"
import type { Thesis } from "@/types"

import "react-pdf/dist/Page/AnnotationLayer.css"
import "react-pdf/dist/Page/TextLayer.css"
import { ThesisFormatDialog } from "./thesis-format-dialog"

pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url
).toString()

interface DocxPreviewProps {
  thesis: Thesis
}

export const DocxPreview = ({ thesis }: DocxPreviewProps) => {
  const [numPages, setNumPages] = useState<number>(0)
  const [loading, setLoading] = useState<boolean>(true)
  const [autoGenerating, setAutoGenerating] = useState<boolean>(false)
  const { generatePdf, isGeneratePdfLoading } = useThesisApi()

  const pdfFileUrl = useMemo(
    () => (thesis.pdf_path ? createApiEndpoint(thesis.pdf_path) : null),
    [thesis.pdf_path]
  )

  useEffect(() => {
    setNumPages(0)
    setLoading(true)
  }, [thesis.pdf_path])

  // Auto-generate PDF if no PDF exists
  useEffect(() => {
    const autoGeneratePdf = async () => {
      if (!thesis.pdf_path && !autoGenerating && !isGeneratePdfLoading) {
        setAutoGenerating(true)
        try {
          await generatePdf(thesis.id)
        } catch {
          // Handle error silently or show notification
        } finally {
          setAutoGenerating(false)
        }
      }
    }

    autoGeneratePdf()
  }, [thesis.pdf_path, thesis.id, generatePdf, autoGenerating, isGeneratePdfLoading])

  const onDocumentLoadSuccess = useCallback(({ numPages }: { numPages: number }) => {
    setLoading(false)
    setNumPages(numPages)
  }, [])

  const handleReloadPdf = async () => {
    await generatePdf(thesis.id)
  }

  if (!pdfFileUrl) {
    if (isGeneratePdfLoading || autoGenerating) {
      return (
        <div className="flex h-full items-center justify-center p-8">
          <div className="flex flex-col items-center space-y-4">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
            <p className="text-sm text-muted-foreground">生成 PDF 中...</p>
          </div>
        </div>
      )
    }

    return (
      <div className="flex h-full items-center justify-center p-8">
        <p className="text-sm text-muted-foreground">No PDF available for this thesis.</p>
      </div>
    )
  }

  return (
    <div className="relative flex h-full select-none flex-col">
      <div className="flex-1 overflow-auto">
        <div className="flex justify-center p-4">
          <Document
            file={pdfFileUrl}
            loading={<LoadingPdf />}
            onLoadSuccess={onDocumentLoadSuccess}
          >
            {Array.from({ length: numPages }, (_, index) => (
              <div key={`page_${index + 1}`} className="mb-4 overflow-hidden rounded-lg shadow-lg">
                <Page
                  renderAnnotationLayer
                  renderTextLayer
                  pageNumber={index + 1}
                  width={undefined}
                />
              </div>
            ))}
          </Document>
        </div>
      </div>

      {!loading && (
        <div className="absolute right-8 top-4 z-10 flex items-center gap-2">
          <ThesisFormatDialog
            thesis={thesis}
            trigger={
              <Button size="icon" title="Format Settings" variant="outline">
                <Settings className="h-4 w-4" />
              </Button>
            }
          />
          <DocxActions
            isReloading={isGeneratePdfLoading}
            pdfUrl={pdfFileUrl}
            thesisId={thesis.id}
            onReload={handleReloadPdf}
          />
        </div>
      )}
    </div>
  )
}

const LoadingPdf = () => (
  <div className="flex min-h-[600px] flex-col items-center justify-center space-y-4 p-8">
    <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
    <p className="text-sm text-muted-foreground">載入 PDF 中...</p>
  </div>
)

const DocxActions = ({
  pdfUrl,
  thesisId,
  onReload,
  isReloading,
}: {
  pdfUrl: string
  thesisId: string
  onReload: () => Promise<void>
  isReloading: boolean
}) => {
  const { downloadDocx } = useThesisApi()

  const handleOpenInNewWindow = () => {
    window.open(pdfUrl, "_blank", "noopener,noreferrer")
  }

  const handleDownloadDocx = async () => {
    await downloadDocx(thesisId)
  }

  const handleReload = async () => {
    await onReload()
  }

  return (
    <div className="flex items-center gap-2">
      <Tooltip>
        <TooltipTrigger asChild>
          <Button disabled={isReloading} size="icon" variant="outline" onClick={handleReload}>
            <RefreshCw className={`h-4 w-4 ${isReloading ? "animate-spin" : ""}`} />
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Reload PDF</p>
        </TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button size="icon" variant="outline" onClick={handleDownloadDocx}>
            <Download className="h-4 w-4" />
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Download DOCX</p>
        </TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button size="icon" variant="outline" onClick={handleOpenInNewWindow}>
            <ExternalLink className="h-4 w-4" />
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>Open in New Window</p>
        </TooltipContent>
      </Tooltip>
    </div>
  )
}
