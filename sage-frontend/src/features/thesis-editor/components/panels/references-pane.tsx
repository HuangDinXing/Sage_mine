"use client"

import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react"

import { ChevronDown, ChevronRight, Plus, Search, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { DragHandle, DraggableList } from "@/components/shared/draggable-list"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Field, FieldError, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { ImportBibtexDialog } from "@/features/thesis-editor/components/panels/import-bibtex-dialog"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useValidationErrors } from "@/features/thesis-editor/hooks/thesis/use-validation-errors"
import { cn } from "@/lib/utils"
import type { Reference } from "@/types/thesis"

const ENTRY_TYPES = [
  "article",
  "book",
  "inproceedings",
  "incollection",
  "thesis",
  "techreport",
  "misc",
] as const

const ERROR_TYPE = "references"
const METADATA_NS = "thesisEditor.metadata"

type ReferenceTextField = "journal" | "volume" | "number" | "pages" | "publisher" | "booktitle"

// Which optional fields make sense for each BibTeX entry type; url and note
// are always shown at the end. (Maps instead of plain objects keep the
// data-driven lookups free of object-injection lint noise.)
const TYPE_FIELDS = new Map<string, ReferenceTextField[]>([
  ["article", ["journal", "volume", "number", "pages"]],
  ["book", ["publisher", "pages"]],
  ["inproceedings", ["booktitle", "publisher", "pages"]],
  ["incollection", ["booktitle", "publisher", "pages"]],
  ["thesis", ["publisher"]],
  ["techreport", ["publisher", "number"]],
  ["misc", []],
])

// thesisEditor.metadata keys per optional field
const FIELD_LABEL_KEYS = new Map<ReferenceTextField, { label: string; placeholder: string }>([
  ["journal", { label: "journalLabel", placeholder: "journalPlaceholder" }],
  ["volume", { label: "volumeLabel", placeholder: "volumePlaceholder" }],
  ["number", { label: "numberLabel", placeholder: "numberPlaceholder" }],
  ["pages", { label: "pagesLabel", placeholder: "pagesPlaceholder" }],
  ["publisher", { label: "publisherLabel", placeholder: "publisherPlaceholder" }],
  ["booktitle", { label: "booktitleLabel", placeholder: "booktitlePlaceholder" }],
])

const REFERENCE_FIELD_GETTERS = new Map<ReferenceTextField, (reference: Reference) => string>([
  ["journal", (reference) => reference.journal ?? ""],
  ["volume", (reference) => reference.volume ?? ""],
  ["number", (reference) => reference.number ?? ""],
  ["pages", (reference) => reference.pages ?? ""],
  ["publisher", (reference) => reference.publisher ?? ""],
  ["booktitle", (reference) => reference.booktitle ?? ""],
])

const referenceFieldValue = (reference: Reference, field: ReferenceTextField): string =>
  REFERENCE_FIELD_GETTERS.get(field)?.(reference) ?? ""

const capitalize = (value: string): string =>
  value.length > 0 ? value.charAt(0).toUpperCase() + value.slice(1) : value

type TranslateFn = (key: string) => string

// Entry types come from data, so guard against values we have no label for.
const entryTypeLabel = (t: TranslateFn, value: string): string =>
  (ENTRY_TYPES as readonly string[]).includes(value) ? t(`entryType${capitalize(value)}`) : value

const matchesQuery = (reference: Reference, query: string): boolean => {
  if (query.length === 0) return true
  const haystack = [reference.cite_key, reference.title ?? "", reference.author ?? ""]
    .join(" ")
    .toLowerCase()
  return haystack.includes(query.toLowerCase())
}

export function ReferencesPane() {
  const t = useTranslations(METADATA_NS)
  const tValidation = useTranslations("validation")
  const { thesis, removeReference, updateReferences, updateContent } = useThesisDataContext()

  const references = useMemo(() => thesis?.references ?? [], [thesis?.references])
  const existingCiteKeys = useMemo(
    () => references.map((reference) => reference.cite_key),
    [references]
  )
  const [query, setQuery] = useState("")
  const [expandedId, setExpandedId] = useState<string | null>(null)

  // cite keys as last committed (on blur) — used to rewrite [@key] citations
  // in the content when a key is renamed.
  const committedKeys = useRef<Record<string, string>>({})
  useEffect(() => {
    const keyMap: Record<string, string> = {}
    for (const reference of references) {
      keyMap[reference.id] = committedKeys.current[reference.id] ?? reference.cite_key
    }
    committedKeys.current = keyMap
  }, [references])

  // Push required-field problems into the shared validation store (rail badge
  // + save guard).
  const errorMessages = useMemo(() => {
    const messages: string[] = []
    references.forEach((reference, index) => {
      if (reference.cite_key.trim().length === 0) {
        messages.push(
          tValidation("referencePrefix", { n: index + 1, message: tValidation("citeKeyRequired") })
        )
      }
      if (reference.entry_type.trim().length === 0) {
        messages.push(
          tValidation("referencePrefix", {
            n: index + 1,
            message: tValidation("entryTypeRequired"),
          })
        )
      }
    })
    return messages
  }, [references, tValidation])

  useValidationErrors(ERROR_TYPE, errorMessages)

  const updateField = useCallback(
    (id: string, field: keyof Reference, value: string | number | undefined) => {
      updateReferences((prev) =>
        prev.map((reference) =>
          reference.id === id ? { ...reference, [field]: value } : reference
        )
      )
    },
    [updateReferences]
  )

  const commitCiteKey = useCallback(
    (reference: Reference) => {
      const oldKey = committedKeys.current[reference.id] ?? ""
      const newKey = reference.cite_key.trim()
      if (oldKey.length === 0 || newKey.length === 0 || oldKey === newKey) return

      // Rewrite [@oldKey] citations in the body to the new key.
      updateContent((content) => content.split(`[@${oldKey}]`).join(`[@${newKey}]`))
      committedKeys.current[reference.id] = newKey
    },
    [updateContent]
  )

  const addReferenceEntry = useCallback(() => {
    if (thesis == null) return
    const id = crypto.randomUUID()
    const entry: Reference = { id, thesis_id: thesis.id, entry_type: "article", cite_key: "" }
    updateReferences([...references, entry])
    setExpandedId(id)
  }, [thesis, references, updateReferences])

  const visibleReferences = useMemo(
    () => references.filter((reference) => matchesQuery(reference, query.trim())),
    [references, query]
  )

  // Stable, id-based handlers so each memoized row keeps a constant prop set —
  // editing or expanding one reference no longer re-renders the whole list.
  const toggleRow = useCallback((id: string) => {
    setExpandedId((current) => (current === id ? null : id))
  }, [])

  const removeRow = useCallback(
    (id: string) => {
      setExpandedId((current) => (current === id ? null : current))
      removeReference(id)
    },
    [removeReference]
  )

  const renderRow = useCallback(
    (reference: Reference) => (
      <ReferenceRow
        expanded={expandedId === reference.id}
        reference={reference}
        onCommitCiteKey={commitCiteKey}
        onFieldChange={updateField}
        onRemove={removeRow}
        onToggle={toggleRow}
      />
    ),
    [expandedId, commitCiteKey, updateField, removeRow, toggleRow]
  )

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <div className="relative flex-1">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="pl-8"
            placeholder={t("searchReferencesPlaceholder")}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
            }}
          />
        </div>
        {thesis != null ? (
          <ImportBibtexDialog
            existingCiteKeys={existingCiteKeys}
            thesisId={thesis.id}
            onImport={(imported) => {
              updateReferences([...references, ...imported])
            }}
          />
        ) : null}
        <Button size="sm" variant="outline" onClick={addReferenceEntry}>
          <Plus className="mr-1 h-4 w-4" />
          {t("addReference")}
        </Button>
      </div>

      {errorMessages.length > 0 ? (
        <FieldError errors={errorMessages.map((message) => ({ message }))} />
      ) : null}

      {visibleReferences.length === 0 ? (
        <p className="py-8 text-center text-sm text-muted-foreground">
          {references.length === 0 ? t("referencesEmpty") : t("noMatchingReferences")}
        </p>
      ) : (
        <DraggableList
          className="space-y-2"
          getItemId={(reference) => reference.id}
          items={visibleReferences}
          renderItem={renderRow}
          onItemsReorder={(reordered) => {
            // Only reorder when the full list is visible; a filtered drag
            // would silently drop the hidden entries.
            if (reordered.length === references.length) {
              updateReferences(reordered)
            }
          }}
        />
      )}
    </div>
  )
}

interface ReferenceRowProps {
  reference: Reference
  expanded: boolean
  onToggle: (id: string) => void
  onRemove: (id: string) => void
  onFieldChange: (id: string, field: keyof Reference, value: string | number | undefined) => void
  onCommitCiteKey: (reference: Reference) => void
}

// Memoized: the parent passes stable id-based handlers, so a row only re-renders
// when its own reference or expanded state changes — not when a sibling is
// edited or the list re-renders.
const ReferenceRow = memo(function ReferenceRow({
  reference,
  expanded,
  onToggle,
  onRemove,
  onFieldChange,
  onCommitCiteKey,
}: ReferenceRowProps) {
  const t = useTranslations(METADATA_NS)
  const hasProblem =
    reference.cite_key.trim().length === 0 || reference.entry_type.trim().length === 0

  return (
    <div className={cn("rounded-lg border", hasProblem && "border-destructive/50")}>
      <div className="flex w-full items-center gap-2 px-2 py-1.5">
        <DragHandle label={t("dragToReorder")} />
        <button
          className="flex min-w-0 flex-1 items-center gap-2 text-left"
          type="button"
          onClick={() => {
            onToggle(reference.id)
          }}
        >
          {expanded ? (
            <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" />
          ) : (
            <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
          )}
          <Badge className="shrink-0 text-xs font-normal" variant="outline">
            {entryTypeLabel(t, reference.entry_type)}
          </Badge>
          <span className="shrink-0 font-mono text-xs text-muted-foreground">
            {reference.cite_key.length > 0 ? reference.cite_key : "—"}
          </span>
          <span className="min-w-0 flex-1 truncate text-sm">
            {(reference.title?.length ?? 0) > 0 ? reference.title : t("untitledReference")}
          </span>
          {reference.year != null ? (
            <span className="shrink-0 text-xs text-muted-foreground">{reference.year}</span>
          ) : null}
        </button>
        <Button
          className="h-7 w-7 shrink-0"
          size="icon"
          title={t("removeReference")}
          variant="ghost"
          onClick={() => {
            onRemove(reference.id)
          }}
        >
          <Trash2 className="h-4 w-4" />
          <span className="sr-only">{t("removeReference")}</span>
        </Button>
      </div>

      {expanded ? (
        <ReferenceEditor
          reference={reference}
          onCommitCiteKey={() => {
            onCommitCiteKey(reference)
          }}
          onFieldChange={(field, value) => {
            onFieldChange(reference.id, field, value)
          }}
        />
      ) : null}
    </div>
  )
})

interface ReferenceEditorProps {
  reference: Reference
  // Bound to the row's id by the parent, so the editor stays field/value-based.
  onFieldChange: (field: keyof Reference, value: string | number | undefined) => void
  onCommitCiteKey: () => void
}

function ReferenceEditor({ reference, onFieldChange, onCommitCiteKey }: ReferenceEditorProps) {
  const t = useTranslations(METADATA_NS)
  const typeFields = TYPE_FIELDS.get(reference.entry_type) ?? []

  return (
    <div className="grid grid-cols-1 gap-4 border-t p-4 md:grid-cols-2">
      <Field>
        <FieldLabel htmlFor={`reference-entry-type-${reference.id}`}>
          {t("entryTypeLabel")}
        </FieldLabel>
        <Select
          value={reference.entry_type.length > 0 ? reference.entry_type : undefined}
          onValueChange={(value) => {
            onFieldChange("entry_type", value)
          }}
        >
          <SelectTrigger id={`reference-entry-type-${reference.id}`}>
            <SelectValue placeholder={t("selectEntryType")} />
          </SelectTrigger>
          <SelectContent>
            {ENTRY_TYPES.map((entryType) => (
              <SelectItem key={entryType} value={entryType}>
                {entryTypeLabel(t, entryType)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field data-invalid={reference.cite_key.trim().length === 0}>
        <FieldLabel htmlFor={`reference-cite-key-${reference.id}`}>{t("citeKeyLabel")}</FieldLabel>
        <Input
          aria-invalid={reference.cite_key.trim().length === 0}
          className="font-mono"
          id={`reference-cite-key-${reference.id}`}
          placeholder={t("citeKeyPlaceholder")}
          value={reference.cite_key}
          onBlur={onCommitCiteKey}
          onChange={(e) => {
            onFieldChange("cite_key", e.target.value)
          }}
        />
      </Field>

      <Field className="md:col-span-2">
        <FieldLabel htmlFor={`reference-title-${reference.id}`}>{t("refTitleLabel")}</FieldLabel>
        <Input
          id={`reference-title-${reference.id}`}
          placeholder={t("refTitlePlaceholder")}
          value={reference.title ?? ""}
          onChange={(e) => {
            onFieldChange("title", e.target.value)
          }}
        />
      </Field>

      <Field>
        <FieldLabel htmlFor={`reference-author-${reference.id}`}>{t("refAuthorLabel")}</FieldLabel>
        <Input
          id={`reference-author-${reference.id}`}
          placeholder={t("authorNamePlaceholder")}
          value={reference.author ?? ""}
          onChange={(e) => {
            onFieldChange("author", e.target.value)
          }}
        />
      </Field>

      <Field>
        <FieldLabel htmlFor={`reference-year-${reference.id}`}>{t("yearLabel")}</FieldLabel>
        <Input
          id={`reference-year-${reference.id}`}
          inputMode="numeric"
          placeholder={t("yearPlaceholder")}
          type="number"
          value={reference.year ?? ""}
          onChange={(e) => {
            onFieldChange(
              "year",
              e.target.value.length > 0 ? parseInt(e.target.value, 10) : undefined
            )
          }}
        />
      </Field>

      {typeFields.map((field) => {
        const labelKeys = FIELD_LABEL_KEYS.get(field)
        if (labelKeys == null) return null

        return (
          <Field key={field}>
            <FieldLabel htmlFor={`reference-${field}-${reference.id}`}>
              {t(labelKeys.label)}
            </FieldLabel>
            <Input
              id={`reference-${field}-${reference.id}`}
              placeholder={t(labelKeys.placeholder)}
              value={referenceFieldValue(reference, field)}
              onChange={(e) => {
                onFieldChange(field, e.target.value)
              }}
            />
          </Field>
        )
      })}

      <Field className="md:col-span-2">
        <FieldLabel htmlFor={`reference-url-${reference.id}`}>{t("urlLabel")}</FieldLabel>
        <Input
          id={`reference-url-${reference.id}`}
          placeholder={t("urlPlaceholder")}
          type="url"
          value={reference.url ?? ""}
          onChange={(e) => {
            onFieldChange("url", e.target.value)
          }}
        />
      </Field>

      <Field className="md:col-span-2">
        <FieldLabel htmlFor={`reference-note-${reference.id}`}>{t("noteLabel")}</FieldLabel>
        <Textarea
          id={`reference-note-${reference.id}`}
          placeholder={t("notePlaceholder")}
          rows={2}
          value={reference.note ?? ""}
          onChange={(e) => {
            onFieldChange("note", e.target.value)
          }}
        />
      </Field>
    </div>
  )
}
