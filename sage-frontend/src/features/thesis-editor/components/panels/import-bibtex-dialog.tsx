"use client"

import { useCallback, useEffect, useRef, useState } from "react"

import { AlertCircle, FileUp, Loader2, Upload } from "lucide-react"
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
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { parseBibtex } from "@/features/thesis-editor/lib/bibtex"
import type { Reference } from "@/types/thesis"

const METADATA_NS = "thesisEditor.metadata"
const PARSE_DEBOUNCE_MS = 400

interface ImportBibtexDialogProps {
  thesisId: string
  // Cite keys already in the thesis; matching entries are skipped on import.
  existingCiteKeys: string[]
  onImport: (references: Reference[]) => void
}

interface Preview {
  drafts: Reference[]
  duplicates: number
  errorCount: number
  failed: boolean
}

export function ImportBibtexDialog({
  thesisId,
  existingCiteKeys,
  onImport,
}: ImportBibtexDialogProps) {
  const t = useTranslations(METADATA_NS)
  const tCommon = useTranslations("common")

  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState("paste")
  const [text, setText] = useState("")
  const [fileName, setFileName] = useState("")
  const [isParsing, setIsParsing] = useState(false)
  const [preview, setPreview] = useState<Preview | null>(null)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Clear any pending debounce timer on unmount.
  useEffect(
    () => () => {
      if (timerRef.current != null) clearTimeout(timerRef.current)
    },
    []
  )

  // Parse and dedupe against existing/duplicate cite keys. Runs from the
  // debounce timer, so its setState calls happen outside React's render/effect
  // cycle. The parser import is cached after the first run.
  const parseAndPreview = useCallback(
    async (trimmed: string) => {
      try {
        const { references, errorCount } = await parseBibtex(trimmed)
        const seen = new Set(existingCiteKeys.map((key) => key.trim()))
        const drafts: Reference[] = []
        let duplicates = 0
        for (const reference of references) {
          const key = reference.cite_key.trim()
          if (key.length > 0 && seen.has(key)) {
            duplicates += 1
            continue
          }
          if (key.length > 0) seen.add(key)
          drafts.push({ ...reference, id: crypto.randomUUID(), thesis_id: thesisId })
        }
        setPreview({ drafts, duplicates, errorCount, failed: false })
      } catch {
        setPreview({ drafts: [], duplicates: 0, errorCount: 0, failed: true })
      } finally {
        setIsParsing(false)
      }
    },
    [existingCiteKeys, thesisId]
  )

  // Debounce parsing as the input changes (typing or a loaded file).
  const scheduleParse = useCallback(
    (value: string) => {
      if (timerRef.current != null) clearTimeout(timerRef.current)
      const trimmed = value.trim()
      if (trimmed.length === 0) {
        setPreview(null)
        setIsParsing(false)
        return
      }
      setIsParsing(true)
      timerRef.current = setTimeout(() => {
        // parseAndPreview catches its own errors, so this never rejects.
        parseAndPreview(trimmed).catch(() => {})
      }, PARSE_DEBOUNCE_MS)
    },
    [parseAndPreview]
  )

  const updateText = useCallback(
    (value: string) => {
      setText(value)
      scheduleParse(value)
    },
    [scheduleParse]
  )

  const reset = useCallback(() => {
    if (timerRef.current != null) clearTimeout(timerRef.current)
    setText("")
    setFileName("")
    setPreview(null)
    setIsParsing(false)
    setTab("paste")
  }, [])

  const handleFileSelection = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0]
      if (file == null) return
      setFileName(file.name)
      const reader = new FileReader()
      reader.onload = () => {
        updateText(String(reader.result ?? ""))
      }
      reader.readAsText(file)
    },
    [updateText]
  )

  const handleImport = useCallback(() => {
    if (preview == null || preview.drafts.length === 0) return
    onImport(preview.drafts)
    reset()
    setOpen(false)
  }, [preview, onImport, reset])

  const handleOpenChange = useCallback(
    (next: boolean) => {
      if (!next) reset()
      setOpen(next)
    },
    [reset]
  )

  const importableCount = preview?.drafts.length ?? 0

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          <FileUp className="mr-1 h-4 w-4" />
          {t("importBibtex")}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[540px]">
        <DialogHeader>
          <DialogTitle>{t("importBibtex")}</DialogTitle>
          <DialogDescription>{t("importBibtexDescription")}</DialogDescription>
        </DialogHeader>

        <Tabs value={tab} onValueChange={setTab}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="paste">{t("bibtexTabPaste")}</TabsTrigger>
            <TabsTrigger value="upload">{t("bibtexTabUpload")}</TabsTrigger>
          </TabsList>

          <TabsContent className="pt-3" value="paste">
            <Textarea
              className="min-h-[200px] font-mono text-xs"
              placeholder={t("bibtexPlaceholder")}
              value={text}
              onChange={(e) => {
                updateText(e.target.value)
              }}
            />
          </TabsContent>

          <TabsContent className="space-y-2 pt-3" value="upload">
            <Label htmlFor="bibtex-file">{t("bibtexFileLabel")}</Label>
            <Input
              accept=".bib,.bibtex,text/plain"
              className="cursor-pointer"
              id="bibtex-file"
              type="file"
              onChange={handleFileSelection}
            />
            {fileName !== "" ? <p className="text-sm text-muted-foreground">{fileName}</p> : null}
          </TabsContent>
        </Tabs>

        <div className="min-h-5 text-sm">
          <ParsePreview isParsing={isParsing} preview={preview} t={t} />
        </div>

        <div className="flex justify-end gap-2">
          <Button type="button" variant="outline" onClick={() => handleOpenChange(false)}>
            {tCommon("cancel")}
          </Button>
          <Button
            disabled={isParsing || importableCount === 0}
            type="button"
            onClick={handleImport}
          >
            <Upload className="mr-1 h-4 w-4" />
            {t("bibtexImportAction", { count: importableCount })}
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}

function ParsePreview({
  isParsing,
  preview,
  t,
}: {
  isParsing: boolean
  preview: Preview | null
  t: (key: string, values?: Record<string, string | number>) => string
}) {
  if (isParsing) {
    return (
      <span className="flex items-center gap-1.5 text-muted-foreground">
        <Loader2 className="h-3.5 w-3.5 animate-spin" />
        {t("bibtexParsing")}
      </span>
    )
  }

  if (preview == null) return null

  if (preview.failed) {
    return (
      <span className="flex items-center gap-1.5 text-destructive">
        <AlertCircle className="h-3.5 w-3.5" />
        {t("bibtexParseFailed")}
      </span>
    )
  }

  const { drafts, duplicates, errorCount } = preview
  if (drafts.length === 0 && duplicates === 0 && errorCount === 0) {
    return <span className="text-muted-foreground">{t("bibtexNoEntries")}</span>
  }

  return (
    <span className="text-muted-foreground">
      {t("bibtexImportable", { count: drafts.length })}
      {duplicates > 0 ? ` · ${t("bibtexDuplicates", { count: duplicates })}` : ""}
      {errorCount > 0 ? ` · ${t("bibtexErrorCount", { count: errorCount })}` : ""}
    </span>
  )
}
