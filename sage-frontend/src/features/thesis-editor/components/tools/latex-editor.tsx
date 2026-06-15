"use client"

import { useState } from "react"

import { ActivityIcon as Function } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { renderLatex } from "@/features/thesis-editor/lib/latex-renderer"

// Import KaTeX CSS
import "katex/dist/katex.min.css"

interface LatexEditorProps {
  open?: boolean
  onOpenChange?: (open: boolean) => void
  trigger?: React.ReactNode
  onInsert: (latexCode: string, isInline: boolean) => void
}

export function LatexEditor({
  open: controlledOpen,
  onOpenChange,
  trigger,
  onInsert,
}: LatexEditorProps) {
  const t = useTranslations("thesisEditor.tools")
  const tCommon = useTranslations("common")
  const [internalOpen, setInternalOpen] = useState(false)
  const [latexCode, setLatexCode] = useState("")
  const [isInline, setIsInline] = useState(false)
  const [previewHtml, setPreviewHtml] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<string>("inline")

  // Use controlled open state if provided, otherwise use internal state
  const open = controlledOpen ?? internalOpen
  const setOpen = onOpenChange ?? setInternalOpen

  const generatePreview = () => {
    if (latexCode.trim() === "") {
      setPreviewHtml("")
      setError(null)
      return
    }

    try {
      const html = renderLatex(latexCode, !isInline)
      setPreviewHtml(html)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setPreviewHtml("")
    }
  }

  const handleTabChange = (value: string) => {
    setActiveTab(value)
    setIsInline(value === "inline")
    setLatexCode("")
    setPreviewHtml("")
    setError(null)
  }

  const handleInsert = () => {
    if (latexCode.trim() === "") return

    onInsert(latexCode, isInline)
    setOpen(false)
    setLatexCode("")
    setPreviewHtml("")
    setError(null)
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      {/* Use custom trigger if provided, otherwise use default */}
      <DialogTrigger asChild>
        {trigger ?? (
          <Button className="h-8 w-8 p-0" size="sm" title={t("insertLatex")} variant="ghost">
            <Function className="h-4 w-4" />
            <span className="sr-only">{t("insertLatex")}</span>
          </Button>
        )}
      </DialogTrigger>
      <DialogContent className="sm:max-w-[550px]">
        <DialogHeader>
          <DialogTitle>{t("insertLatexFormula")}</DialogTitle>
          <DialogDescription>{t("insertLatexFormulaDescription")}</DialogDescription>
        </DialogHeader>
        <Tabs
          className="mt-4"
          defaultValue="inline"
          value={activeTab}
          onValueChange={handleTabChange}
        >
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="inline">{t("inlineFormula")}</TabsTrigger>
            <TabsTrigger value="block">{t("blockFormula")}</TabsTrigger>
          </TabsList>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="latex-code">{t("latexCode")}</Label>
              <Textarea
                id="latex-code"
                value={latexCode}
                placeholder={
                  isInline
                    ? "E = mc^2"
                    : "\\frac{d}{dx}\\left( \\int_{0}^{x} f(u)\\,du\\right)=f(x)"
                }
                onChange={(e) => setLatexCode(e.target.value)}
              />
            </div>
            <Button disabled={latexCode.trim() === ""} onClick={generatePreview}>
              {t("previewButton")}
            </Button>
            {error != null && error !== "" ? (
              <div className="rounded border border-red-200 bg-red-50 p-2 text-sm text-red-500 dark:bg-red-900/20">
                {error}
              </div>
            ) : null}
            {previewHtml !== "" ? (
              <div className="mt-4 flex items-center justify-center rounded-md border bg-white p-4 dark:bg-gray-800">
                {/* eslint-disable-next-line react/no-danger -- KaTeX-rendered markup from renderLatex, not raw user HTML */}
                <div dangerouslySetInnerHTML={{ __html: previewHtml }} />
              </div>
            ) : null}
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="outline" onClick={() => setOpen(false)}>
                {tCommon("cancel")}
              </Button>
              <Button
                disabled={latexCode.trim() === "" || (error != null && error !== "")}
                onClick={handleInsert}
              >
                {t("insert")}
              </Button>
            </div>
          </div>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
