"use client"

import { useState } from "react"

import {
  Loader2,
  AlertCircle,
  FileText,
  Download,
  ExternalLink,
  FileTextIcon as FileText2,
} from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { getTranslation } from "@/lib/translations"
import type { Language } from "@/lib/translations"

interface Author {
  id: string
  name: string
  email: string
}

interface DocumentMetadata {
  title: string
  authors: Author[]
  keywords: string[]
  references: string[]
}

interface PdfPreviewProps {
  markdown: string
  metadata?: DocumentMetadata
  language?: Language
}

export function PdfPreview({ markdown, metadata, language = "en" }: PdfPreviewProps) {
  const [isLoading, setIsLoading] = useState(false)
  const [pdfUrl, setPdfUrl] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Translation helper
  const t = (key: any) => getTranslation(language, key)

  // Function to simulate API call to generate PDF
  const generatePdf = async () => {
    setIsLoading(true)
    setError(null)

    try {
      // Simulate API call with a delay
      await new Promise(resolve => setTimeout(resolve, 2000))

      // Randomly simulate an error (20% chance)
      if (Math.random() < 0.2) {
        throw new Error(
          language === "en"
            ? "PDF generation service is temporarily unavailable. Please try again later."
            : "PDF 生成服務暫時不可用。請稍後再試。"
        )
      }

      // This is a simplified PDF data URL for demonstration
      // In a real app, this would come from your API
      const fakePdfUrl = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
      setPdfUrl(fakePdfUrl)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : language === "en"
            ? "An unknown error occurred"
            : "發生未知錯誤"
      )
    } finally {
      setIsLoading(false)
    }
  }

  // Function to download the PDF
  const downloadPdf = () => {
    if (!pdfUrl) return

    // Create a temporary anchor element
    const a = document.createElement("a")
    a.href = pdfUrl
    a.download = metadata?.title ? `${metadata.title}.pdf` : "document.pdf"
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
  }

  // Function to download as Word (simulated)
  const downloadWord = () => {
    if (!pdfUrl) return

    // In a real app, you would convert to Word format
    // For this demo, we'll just simulate it
    const a = document.createElement("a")
    a.href = pdfUrl
    a.download = metadata?.title ? `${metadata.title}.docx` : "document.docx"
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
  }

  // Function to open PDF in new tab
  const openInNewTab = () => {
    if (pdfUrl) {
      window.open(pdfUrl, "_blank")
    }
  }

  return (
    <div className="flex h-full flex-col space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">PDF {language === "en" ? "Preview" : "預覽"}</h2>
        <div className="flex gap-2">
          <Button className="flex items-center gap-2" disabled={isLoading} onClick={generatePdf}>
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                {language === "en" ? "Generating PDF..." : "生成 PDF 中..."}
              </>
            ) : (
              <>
                <FileText className="h-4 w-4" />
                {t("generatePDF")}
              </>
            )}
          </Button>
          {pdfUrl ? (
            <>
              <Button className="flex items-center gap-2" variant="outline" onClick={downloadPdf}>
                <Download className="h-4 w-4" />
                {t("downloadPDF")}
              </Button>
              <Button className="flex items-center gap-2" variant="outline" onClick={downloadWord}>
                <FileText2 className="h-4 w-4" />
                {t("downloadWord")}
              </Button>
              <Button className="flex items-center gap-2" variant="outline" onClick={openInNewTab}>
                <ExternalLink className="h-4 w-4" />
                {t("openInNewTab")}
              </Button>
            </>
          ) : null}
        </div>
      </div>

      {error ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{language === "en" ? "Error" : "錯誤"}</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      <div className="flex-1 overflow-hidden rounded-md border bg-muted/20">
        {isLoading ? (
          <div className="flex h-full flex-col items-center justify-center">
            <Loader2 className="mb-4 h-12 w-12 animate-spin text-muted-foreground" />
            <p className="text-muted-foreground">
              {language === "en"
                ? "Generating PDF from your markdown..."
                : "從您的 markdown 生成 PDF..."}
            </p>
            <p className="mt-2 text-sm text-muted-foreground">
              {language === "en" ? "This may take a few moments" : "這可能需要一些時間"}
            </p>
          </div>
        ) : pdfUrl ? (
          <iframe className="h-full w-full border-0" src={pdfUrl} title="PDF Preview" />
        ) : (
          <div className="flex h-full flex-col items-center justify-center text-muted-foreground">
            <FileText className="mb-4 h-16 w-16" />
            <p>
              {language === "en"
                ? 'Click "Generate PDF" to create a PDF from your markdown'
                : '點擊 "生成 PDF" 從您的 markdown 創建 PDF'}
            </p>
            {metadata?.title ? (
              <p className="mt-2 text-sm">
                {language === "en" ? "Document" : "文檔"}: {metadata.title}
              </p>
            ) : null}
          </div>
        )}
      </div>
    </div>
  )
}
