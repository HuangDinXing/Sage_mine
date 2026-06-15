"use client"

import { useCallback, useMemo, useState } from "react"

import "react-pdf/dist/Page/AnnotationLayer.css"
import "react-pdf/dist/Page/TextLayer.css"

import { Download, ExternalLink, Loader2, RefreshCw } from "lucide-react"
import { useTranslations } from "next-intl"

import dynamic from "next/dynamic"

import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useThesisApi } from "@/features/thesis-editor/hooks/thesis/use-thesis-api"
import { createApiEndpoint } from "@/lib/api/core"
import type { Thesis } from "@/types"

// Dynamically imported to prevent `DOMMatrix is not defined` during SSR —
// react-pdf relies on browser-only Canvas/DOM APIs unavailable in Node.js.
const Document = dynamic(
  async () => {
    const mod = await import("react-pdf")
    mod.pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${mod.pdfjs.version}/build/pdf.worker.min.mjs`
    return mod.Document
  },
  { ssr: false }
)

const Page = dynamic(async () => (await import("react-pdf")).Page, { ssr: false })

// Suppress pdf.js' benign warn-level noise. Because every page is rendered
// eagerly with a text layer, navigating away from the preview unmounts the
// Document and destroys the worker while `getTextContent` tasks are still in
// flight, which pdf.js logs as "Worker task was terminated" warnings. Lowering
// verbosity to errors-only (VerbosityLevel.ERRORS = 0) silences those harmless
// cancellation messages without affecting text selection. Defined at module
// scope so the object identity stays stable across renders (react-pdf reloads
// the document if `options` changes).
const PDF_OPTIONS = { verbosity: 0 }

interface DocxPreviewProps {
  thesis: Thesis
}

const PREVIEW_NAMESPACE = "thesisEditor.preview"

export const DocxPreview = ({ thesis }: DocxPreviewProps) => {
  const t = useTranslations(PREVIEW_NAMESPACE)
  const [numPages, setNumPages] = useState<number>(0)
  const [loading, setLoading] = useState<boolean>(true)
  const [loadError, setLoadError] = useState<boolean>(false)
  const { generatePdf, isGeneratePdfLoading } = useThesisApi()

  const pdfFileUrl = useMemo(
    () =>
      thesis.pdf_path != null && thesis.pdf_path !== "" ? createApiEndpoint(thesis.pdf_path) : null,
    [thesis.pdf_path]
  )

  // Reset viewer state when the PDF path changes (render-time reset instead
  // of an effect, per react-hooks/set-state-in-effect)
  const [prevPdfPath, setPrevPdfPath] = useState<string | undefined>(thesis.pdf_path)
  if (prevPdfPath !== thesis.pdf_path) {
    setPrevPdfPath(thesis.pdf_path)
    setNumPages(0)
    setLoading(true)
    setLoadError(false)
  }

  const onDocumentLoadSuccess = useCallback(({ numPages: loadedPages }: { numPages: number }) => {
    setLoading(false)
    setNumPages(loadedPages)
  }, [])

  const onDocumentLoadError = useCallback(() => {
    setLoading(false)
    setLoadError(true)
  }, [])

  const handleReloadPdf = async () => {
    await generatePdf(thesis.id)
  }

  if (pdfFileUrl == null || loadError) {
    if (isGeneratePdfLoading) {
      return (
        <div className="flex h-full items-center justify-center p-8">
          <div className="flex flex-col items-center space-y-4">
            <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
            <p className="text-sm text-muted-foreground">{t("generatingPdf")}</p>
          </div>
        </div>
      )
    }

    return (
      <div className="flex h-full items-center justify-center p-8">
        <div className="flex flex-col items-center space-y-4">
          <p className="text-sm text-muted-foreground">
            {loadError ? t("pdfLoadFailed") : t("noPdfAvailable")}
          </p>
          <Button
            disabled={isGeneratePdfLoading}
            size="sm"
            title={t("generatePdf")}
            variant="outline"
            onClick={handleReloadPdf}
          >
            {loadError ? t("regeneratePdf") : t("generatePdf")}
          </Button>
        </div>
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
            options={PDF_OPTIONS}
            onLoadError={onDocumentLoadError}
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

const LoadingPdf = () => {
  const t = useTranslations(PREVIEW_NAMESPACE)

  return (
    <div className="flex min-h-[600px] flex-col items-center justify-center space-y-4 p-8">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      <p className="text-sm text-muted-foreground">{t("loadingPdf")}</p>
    </div>
  )
}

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
  const t = useTranslations(PREVIEW_NAMESPACE)
  const { downloadDocx } = useThesisApi()
  const [isDownloading, setIsDownloading] = useState(false)

  const handleOpenInNewWindow = () => {
    window.open(pdfUrl, "_blank", "noopener,noreferrer")
  }

  const handleDownloadDocx = async () => {
    if (isDownloading) return
    setIsDownloading(true)
    try {
      await downloadDocx(thesisId)
    } finally {
      setIsDownloading(false)
    }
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
          <p>{t("reloadPdf")}</p>
        </TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger asChild>
          <span>
            <Button
              disabled={isDownloading}
              size="icon"
              variant="outline"
              onClick={handleDownloadDocx}
            >
              {isDownloading ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Download className="h-4 w-4" />
              )}
            </Button>
          </span>
        </TooltipTrigger>
        <TooltipContent>
          <p>{isDownloading ? t("downloading") : t("downloadDocx")}</p>
        </TooltipContent>
      </Tooltip>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button size="icon" variant="outline" onClick={handleOpenInNewWindow}>
            <ExternalLink className="h-4 w-4" />
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{t("openInNewWindow")}</p>
        </TooltipContent>
      </Tooltip>
    </div>
  )
}
