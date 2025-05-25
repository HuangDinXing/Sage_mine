"use client"

import { useState } from "react"

import { ActivityIcon as Function } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Label } from "@/components/ui/label"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { renderLatex } from "@/lib/latex-renderer"

// Import KaTeX CSS
import "katex/dist/katex.min.css"

interface LatexEditorProps {
  onInsert: (latexCode: string, isInline: boolean) => void
}

export function LatexEditor({ onInsert }: LatexEditorProps) {
  const [open, setOpen] = useState(false)
  const [latexCode, setLatexCode] = useState("")
  const [isInline, setIsInline] = useState(false)
  const [previewHtml, setPreviewHtml] = useState("")
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<string>("inline")

  const generatePreview = () => {
    if (!latexCode.trim()) {
      setPreviewHtml("")
      setError(null)
      return
    }

    try {
      const html = renderLatex(latexCode, !isInline)
      setPreviewHtml(html)
      setError(null)
    } catch (err) {
      setError((err as Error).message)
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
    if (!latexCode.trim()) return

    onInsert(latexCode, isInline)
    setOpen(false)
    setLatexCode("")
    setPreviewHtml("")
    setError(null)
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="icon" title="Insert LaTeX" variant="ghost">
          <Function className="h-4 w-4" />
          <span className="sr-only">Insert LaTeX</span>
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[550px]">
        <DialogHeader>
          <DialogTitle>Insert LaTeX Formula</DialogTitle>
        </DialogHeader>
        <Tabs
          className="mt-4"
          defaultValue="inline"
          value={activeTab}
          onValueChange={handleTabChange}
        >
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="inline">Inline Formula</TabsTrigger>
            <TabsTrigger value="block">Block Formula</TabsTrigger>
          </TabsList>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="latex-code">LaTeX Code</Label>
              <Textarea
                className="font-mono"
                id="latex-code"
                placeholder={
                  isInline
                    ? "E = mc^2"
                    : "\\frac{d}{dx}\\left( \\int_{0}^{x} f(u)\\,du\\right)=f(x)"
                }
                value={latexCode}
                onChange={e => setLatexCode(e.target.value)}
              />
            </div>
            <Button disabled={!latexCode.trim()} onClick={generatePreview}>
              Preview
            </Button>
            {error ? (
              <div className="rounded border border-red-200 bg-red-50 p-2 text-sm text-red-500 dark:bg-red-900/20">
                {error}
              </div>
            ) : null}
            {previewHtml ? (
              <div className="mt-4 flex items-center justify-center rounded-md border bg-white p-4 dark:bg-gray-800">
                <div dangerouslySetInnerHTML={{ __html: previewHtml }} />
              </div>
            ) : null}
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button disabled={!latexCode.trim() || Boolean(error)} onClick={handleInsert}>
                Insert
              </Button>
            </div>
          </div>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
