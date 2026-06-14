"use client"

import { useMemo, useState } from "react"

import { Search } from "lucide-react"
import { useTranslations } from "next-intl"

import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import type { Reference } from "@/types/models"

interface CitationPickerProps {
  trigger: React.ReactNode
  references: Reference[]
  onSelect: (citeKey: string) => void
}

export function CitationPicker({ trigger, references, onSelect }: CitationPickerProps) {
  const t = useTranslations("thesisEditor.tools")
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState("")

  const filteredReferences = useMemo(() => {
    if (search.trim() === "") return references
    const query = search.toLowerCase()
    return references.filter(
      (ref) =>
        ref.cite_key.toLowerCase().includes(query) ||
        (ref.title?.toLowerCase().includes(query) ?? false) ||
        (ref.author?.toLowerCase().includes(query) ?? false)
    )
  }, [references, search])

  const handleSelect = (citeKey: string) => {
    onSelect(citeKey)
    setOpen(false)
    setSearch("")
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <div className="inline-flex">{trigger}</div>
      </PopoverTrigger>
      <PopoverContent align="start" className="w-80 p-0" onWheel={(e) => e.stopPropagation()}>
        <div className="flex items-center border-b px-3 py-2">
          <Search className="mr-2 h-4 w-4 shrink-0 text-muted-foreground" />
          <Input
            className="h-auto border-0 bg-transparent p-0 shadow-none focus-visible:ring-0 focus-visible:ring-offset-0"
            placeholder={t("searchReferencesPlaceholder")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="max-h-64 overflow-y-auto overscroll-contain">
          {filteredReferences.length === 0 ? (
            <div className="px-3 py-4 text-center text-sm text-muted-foreground">
              {references.length === 0 ? t("noReferencesYet") : t("noMatchingReferences")}
            </div>
          ) : (
            filteredReferences.map((ref) => (
              <button
                key={ref.id}
                className="flex w-full flex-col items-start px-3 py-2 text-left hover:bg-muted/50"
                type="button"
                onClick={() => handleSelect(ref.cite_key)}
              >
                <span className="font-mono text-sm font-medium">@{ref.cite_key}</span>
                {ref.title != null && ref.title !== "" ? (
                  <span className="line-clamp-2 text-xs text-muted-foreground">{ref.title}</span>
                ) : null}
                {ref.author != null && ref.author !== "" ? (
                  <span className="line-clamp-1 text-xs text-muted-foreground/70">
                    {ref.author}
                  </span>
                ) : null}
              </button>
            ))
          )}
        </div>
      </PopoverContent>
    </Popover>
  )
}
