"use client"

import { useState } from "react"

import { motion, AnimatePresence } from "framer-motion"
import { Loader2, AlertCircle, FileText, Download, ExternalLink } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { Thesis } from "@/models/thesis"

interface DocxPreviewProps {
  thesis: Thesis
}

export function DocxPreview({ thesis }: DocxPreviewProps) {
  const [isLoading, setIsLoading] = useState(false)
  const [docxUrl, setDocxUrl] = useState<string | null>(null)
  const [previewHtml, setPreviewHtml] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Function to generate DOCX via API
  const generateDocx = async () => {
    setIsLoading(true)
    setError(null)

    try {
      // Call the API to generate DOCX
      const response = await fetch("/api/docx/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ thesis }),
      })

      if (!response.ok) {
        const errorText = await response.text()
        let errorMessage = `Server responded with status: ${response.status}`

        try {
          const errorData = JSON.parse(errorText)
          if (errorData.error) {
            errorMessage = errorData.error
          }
        } catch (e) {
          // If JSON parsing fails, use the raw error text
          if (errorText) {
            errorMessage = errorText
          }
        }

        throw new Error(errorMessage)
      }

      const data = await response.json()

      if (!data.docxBase64) {
        throw new Error("No DOCX data returned from server")
      }

      // Create a data URL from the base64 string
      const contentType =
        data.contentType ||
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
      const docxDataUrl = `data:${contentType};base64,${data.docxBase64}`
      setDocxUrl(docxDataUrl)

      // For HTML content, we can directly set the preview
      if (contentType === "text/html") {
        setPreviewHtml(atob(data.docxBase64))
      } else {
        // For actual DOCX, we'd need to convert it to HTML (simplified here)
        setPreviewHtml(`
          <div class="p-4">
            <h1>${thesis.title || "Untitled Document"}</h1>
            <div>${thesis.content.substring(0, 500).replace(/\n/g, "<br>")}...</div>
            <p class="text-gray-500 mt-4">Full document available for download</p>
          </div>
        `)
      }
    } catch (err) {
      console.error("Error generating DOCX:", err)
      setError(err instanceof Error ? err.message : "An unknown error occurred")
    } finally {
      setIsLoading(false)
    }
  }

  // Function to download the DOCX
  const downloadDocx = () => {
    if (!docxUrl) return

    try {
      // Create a temporary anchor element
      const a = document.createElement("a")
      a.href = docxUrl
      a.download = thesis.title ? `${thesis.title}.docx` : "document.docx"
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
    } catch (error) {
      console.error("Error downloading DOCX:", error)
      setError("Failed to download the document. Please try again.")
    }
  }

  // Function to open DOCX in new tab
  const openInNewTab = () => {
    if (docxUrl) {
      try {
        window.open(docxUrl, "_blank")
      } catch (error) {
        console.error("Error opening DOCX in new tab:", error)
        setError("Failed to open the document in a new tab. Please try again.")
      }
    }
  }

  return (
    <div className="flex h-full flex-col space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">DOCX Preview</h2>
        <div className="flex gap-2">
          <Button className="flex items-center gap-2" disabled={isLoading} onClick={generateDocx}>
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Generating...
              </>
            ) : (
              <>
                <FileText className="h-4 w-4" />
                Generate DOCX
              </>
            )}
          </Button>

          <AnimatePresence>
            {docxUrl ? (
              <motion.div
                animate={{ opacity: 1, scale: 1 }}
                className="flex gap-2"
                exit={{ opacity: 0, scale: 0.8 }}
                initial={{ opacity: 0, scale: 0.8 }}
                transition={{ duration: 0.2 }}
              >
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button size="icon" variant="outline" onClick={downloadDocx}>
                        <Download className="h-4 w-4" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Download DOCX</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>

                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button size="icon" variant="outline" onClick={openInNewTab}>
                        <ExternalLink className="h-4 w-4" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Open in New Tab</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </motion.div>
            ) : null}
          </AnimatePresence>
        </div>
      </div>

      <AnimatePresence>
        {error ? (
          <motion.div
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            initial={{ opacity: 0, y: -10 }}
          >
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Error</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          </motion.div>
        ) : null}
      </AnimatePresence>

      <div className="flex-1 overflow-hidden rounded-md border bg-muted/20">
        <AnimatePresence mode="wait">
          {isLoading ? (
            <motion.div
              key="loading"
              animate={{ opacity: 1 }}
              className="flex h-full flex-col items-center justify-center"
              exit={{ opacity: 0 }}
              initial={{ opacity: 0 }}
            >
              <Loader2 className="mb-4 h-12 w-12 animate-spin text-muted-foreground" />
              <p className="text-muted-foreground">Generating DOCX from your markdown...</p>
              <p className="mt-2 text-sm text-muted-foreground">This may take a few moments</p>
            </motion.div>
          ) : previewHtml ? (
            <motion.div
              key="preview"
              animate={{ opacity: 1 }}
              className="h-full w-full overflow-auto bg-white p-4 dark:bg-gray-900"
              exit={{ opacity: 0 }}
              initial={{ opacity: 0 }}
            >
              <div
                dangerouslySetInnerHTML={{ __html: previewHtml }}
                className="prose max-w-none dark:prose-invert"
              />
            </motion.div>
          ) : (
            <motion.div
              key="empty"
              animate={{ opacity: 1 }}
              className="flex h-full flex-col items-center justify-center text-muted-foreground"
              exit={{ opacity: 0 }}
              initial={{ opacity: 0 }}
            >
              <FileText className="mb-4 h-16 w-16" />
              <p>Click "Generate DOCX" to create a DOCX from your markdown</p>
              {thesis.title ? <p className="mt-2 text-sm">Document: {thesis.title}</p> : null}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
