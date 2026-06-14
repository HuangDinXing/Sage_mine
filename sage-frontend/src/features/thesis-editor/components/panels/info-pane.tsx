"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"

import { Plus, Trash2, X } from "lucide-react"
import { useTranslations } from "next-intl"

import { DragHandle, DraggableList } from "@/components/shared/draggable-list"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSeparator,
  FieldSet,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useThesisApi } from "@/features/thesis-editor/hooks/thesis/use-thesis-api"
import { useThesisStore, useValidationStore } from "@/features/thesis-editor/store"
import { useToast } from "@/hooks/use-toast"
import { createFullAuthor, createFullKeyword } from "@/lib/factories"
import type { Author, ThesisMetadata, ThesisMetadataUpdate } from "@/types/models"

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/u

const METADATA_NS = "thesisEditor.metadata"

function resizeTextarea(el: HTMLTextAreaElement | null) {
  if (el == null) return
  el.style.height = "auto"
  el.style.height = `${el.scrollHeight}px`
}

// Replace this pane's validation-store entries without touching other types.
// The effect keys off a serialized form so re-renders with equal messages
// don't churn the store.
const useSyncValidationErrors = (type: string, messages: string[]) => {
  const { setErrors, clearErrors } = useValidationStore()
  const serialized = messages.join("\n")

  useEffect(() => {
    clearErrors(type)
    if (serialized.length > 0) {
      const others = useValidationStore.getState().errors.filter((e) => e.type !== type)
      setErrors([...others, ...serialized.split("\n").map((message) => ({ type, message }))])
    }
  }, [type, serialized, setErrors, clearErrors])
}

// All fields write straight to the thesis store on change, so the regular
// auto-save pipeline picks them up — no per-section save buttons.
export const InfoPane = () => (
  <FieldGroup>
    <BasicsSection />
    <FieldSeparator />
    <AuthorsSection />
    <FieldSeparator />
    <KeywordsSection />
    <FieldSeparator />
    <PublicationSection />
  </FieldGroup>
)

function BasicsSection() {
  const tMeta = useTranslations(METADATA_NS)
  const tValidation = useTranslations("validation")
  const { thesis, setTitle, setAbstract, setAcknowledgement } = useThesisDataContext()

  const abstractRef = useRef<HTMLTextAreaElement>(null)
  const acknowledgementRef = useRef<HTMLTextAreaElement>(null)

  const title = thesis?.title ?? ""
  const titleMissing = title.trim().length === 0

  const titleErrors = useMemo(
    () =>
      titleMissing ? [tValidation("titlePrefix", { message: tValidation("titleRequired") })] : [],
    [titleMissing, tValidation]
  )
  useSyncValidationErrors("title", titleErrors)

  useEffect(() => {
    resizeTextarea(abstractRef.current)
    resizeTextarea(acknowledgementRef.current)
  }, [thesis?.abstract, thesis?.acknowledgement])

  if (thesis == null) return null

  return (
    <FieldSet>
      <FieldLegend>{tMeta("sectionBasics")}</FieldLegend>

      <Field data-invalid={titleMissing}>
        <FieldLabel htmlFor="thesis-title">{tMeta("titleLabel")}</FieldLabel>
        <Input
          aria-invalid={titleMissing}
          id="thesis-title"
          placeholder={tMeta("titlePlaceholder")}
          value={title}
          onChange={(e) => {
            setTitle(e.target.value)
          }}
        />
        {titleMissing ? <FieldError>{tValidation("titleRequired")}</FieldError> : null}
      </Field>

      <Field>
        <FieldLabel htmlFor="thesis-abstract">{tMeta("abstractLabel")}</FieldLabel>
        <Textarea
          ref={abstractRef}
          className="resize-none overflow-hidden"
          id="thesis-abstract"
          placeholder={tMeta("abstractPlaceholder")}
          rows={6}
          value={thesis.abstract}
          onChange={(e) => {
            setAbstract(e.target.value)
            resizeTextarea(e.currentTarget)
          }}
        />
      </Field>

      <Field>
        <FieldLabel htmlFor="thesis-acknowledgement">{tMeta("acknowledgementLabel")}</FieldLabel>
        <Textarea
          ref={acknowledgementRef}
          className="resize-none overflow-hidden"
          id="thesis-acknowledgement"
          placeholder={tMeta("acknowledgementPlaceholder")}
          rows={6}
          value={thesis.acknowledgement}
          onChange={(e) => {
            setAcknowledgement(e.target.value)
            resizeTextarea(e.currentTarget)
          }}
        />
      </Field>
    </FieldSet>
  )
}

function authorErrorMessages(
  authors: Author[],
  tValidation: (key: string, values?: Record<string, string | number>) => string
): string[] {
  const messages: string[] = []
  authors.forEach((author, index) => {
    if (author.name.trim().length === 0) {
      messages.push(
        tValidation("authorPrefix", { n: index + 1, message: tValidation("nameRequired") })
      )
    }
    const email = author.email ?? ""
    if (email.length > 0 && !EMAIL_PATTERN.test(email)) {
      messages.push(
        tValidation("authorPrefix", { n: index + 1, message: tValidation("invalidEmail") })
      )
    }
  })
  return messages
}

function AuthorsSection() {
  const tMeta = useTranslations(METADATA_NS)
  const tValidation = useTranslations("validation")
  const { thesis, removeAuthor, updateAuthors } = useThesisDataContext()

  const authors = useMemo(() => thesis?.authors ?? [], [thesis?.authors])

  const authorErrors = useMemo(
    () => authorErrorMessages(authors, tValidation),
    [authors, tValidation]
  )
  useSyncValidationErrors("authors", authorErrors)

  const updateAuthorField = useCallback(
    (id: string, field: "name" | "email", value: string) => {
      updateAuthors((prev) =>
        prev.map((author) => (author.id === id ? { ...author, [field]: value } : author))
      )
    },
    [updateAuthors]
  )

  const addAuthorRow = useCallback(() => {
    if (thesis == null) return
    updateAuthors([...authors, createFullAuthor("", "", thesis.id)])
  }, [thesis, authors, updateAuthors])

  const renderAuthorRow = useCallback(
    (author: Author, index: number) => {
      const nameMissing = author.name.trim().length === 0
      const email = author.email ?? ""
      const emailInvalid = email.length > 0 && !EMAIL_PATTERN.test(email)

      return (
        <div className="flex items-center gap-2">
          <DragHandle label={tMeta("dragToReorder")} />
          <Input
            aria-invalid={nameMissing}
            aria-label={tMeta("nameLabel")}
            className="flex-1"
            placeholder={tMeta("authorNamePlaceholder")}
            value={author.name}
            onChange={(e) => {
              updateAuthorField(author.id, "name", e.target.value)
            }}
          />
          <Input
            aria-invalid={emailInvalid}
            aria-label={tMeta("emailLabel")}
            className="flex-1"
            placeholder={tMeta("authorEmailPlaceholder")}
            type="email"
            value={email}
            onChange={(e) => {
              updateAuthorField(author.id, "email", e.target.value)
            }}
          />
          <Button
            disabled={authors.length === 1}
            size="icon"
            title={tMeta("removeAuthor")}
            variant="ghost"
            onClick={() => {
              removeAuthor(author.id)
            }}
          >
            <Trash2 className="h-4 w-4" />
            <span className="sr-only">{tMeta("removeAuthor", { n: index + 1 })}</span>
          </Button>
        </div>
      )
    },
    [authors.length, removeAuthor, tMeta, updateAuthorField]
  )

  return (
    <FieldSet>
      <FieldLegend>{tMeta("sectionAuthors")}</FieldLegend>
      <FieldDescription>{tMeta("authorsDescription")}</FieldDescription>

      {authors.length === 0 ? (
        <p className="text-sm text-muted-foreground">{tMeta("authorsEmpty")}</p>
      ) : (
        <DraggableList
          className="space-y-2"
          getItemId={(author) => author.id}
          items={authors}
          renderItem={renderAuthorRow}
          onItemsReorder={updateAuthors}
        />
      )}
      {authorErrors.length > 0 ? (
        <FieldError errors={authorErrors.map((message) => ({ message }))} />
      ) : null}

      <Field orientation="horizontal">
        <Button size="sm" type="button" variant="outline" onClick={addAuthorRow}>
          <Plus className="mr-1 h-4 w-4" />
          {tMeta("addAuthor")}
        </Button>
      </Field>
    </FieldSet>
  )
}

function KeywordsSection() {
  const tMeta = useTranslations(METADATA_NS)
  const { thesis, removeKeyword, updateKeywords } = useThesisDataContext()
  const [draft, setDraft] = useState("")

  const keywords = useMemo(() => thesis?.keywords ?? [], [thesis?.keywords])

  const commitDraft = useCallback(() => {
    const name = draft.trim()
    if (thesis == null || name.length === 0) return
    if (!keywords.some((keyword) => keyword.name === name)) {
      updateKeywords([...keywords, createFullKeyword(name, thesis.id)])
    }
    setDraft("")
  }, [draft, thesis, keywords, updateKeywords])

  return (
    <FieldSet>
      <FieldLegend>{tMeta("sectionKeywords")}</FieldLegend>
      <FieldDescription>{tMeta("keywordsDescription")}</FieldDescription>

      {keywords.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {keywords.map((keyword) => (
            <Badge key={keyword.id} className="gap-1 pr-1 text-sm font-normal" variant="secondary">
              {keyword.name}
              <button
                aria-label={tMeta("removeKeyword")}
                className="rounded-full p-0.5 hover:bg-muted-foreground/20"
                type="button"
                onClick={() => {
                  removeKeyword(keyword.id)
                }}
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          ))}
        </div>
      ) : null}

      <Input
        placeholder={tMeta("keywordsInputPlaceholder")}
        value={draft}
        onChange={(e) => {
          setDraft(e.target.value)
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.nativeEvent.isComposing) {
            e.preventDefault()
            commitDraft()
          }
        }}
      />
    </FieldSet>
  )
}

type PublicationFields = ThesisMetadataUpdate

const MONTH_VALUES = Array.from({ length: 12 }, (_, i) => String(i + 1))
const DAY_VALUES = Array.from({ length: 31 }, (_, i) => String(i + 1))
const CLEAR_VALUE = "none"

const normalizeDatePart = (value: string, allowed: string[]): string => {
  const parsed = parseInt(value, 10)
  return allowed.includes(String(parsed)) ? String(parsed) : ""
}

const publicationFieldsFrom = (metadata: ThesisMetadata | undefined): PublicationFields => ({
  advisor: metadata?.advisor ?? "",
  doi: metadata?.doi ?? "",
  defense_year: metadata?.defense_year ?? "",
  defense_month: normalizeDatePart(metadata?.defense_month ?? "", MONTH_VALUES),
  defense_day: normalizeDatePart(metadata?.defense_day ?? "", DAY_VALUES),
})

function PublicationSection() {
  const t = useTranslations("thesisEditor.modes")
  const tToasts = useTranslations("toasts")
  const { thesis } = useThesisDataContext()
  const { updateThesisMetadata } = useThesisApi()
  const setSaveStatus = useThesisStore((state) => state.setSaveStatus)
  const { toast } = useToast()

  const metadata = thesis?.thesis_metadata

  // Local draft keyed to the metadata object it was edited from: when the
  // thesis is refetched (new metadata identity) the draft is discarded and
  // the fields fall back to the fetched values — no state writes in render.
  const [draft, setDraft] = useState<{
    base: ThesisMetadata | undefined
    fields: PublicationFields
  } | null>(null)
  const fields =
    draft != null && draft.base === metadata ? draft.fields : publicationFieldsFrom(metadata)

  // Last payload acknowledged by the API; written only from event handlers.
  const persistedRef = useRef<PublicationFields | null>(null)

  // Saves silently, mirroring the editor auto-save: progress goes to the
  // top-bar save status, only failures raise a toast.
  const persist = useCallback(
    async (next: PublicationFields) => {
      if (thesis == null) return
      const baseline = persistedRef.current ?? publicationFieldsFrom(thesis.thesis_metadata)
      if (JSON.stringify(next) === JSON.stringify(baseline)) return

      setSaveStatus("saving")
      const success = await updateThesisMetadata(thesis.id, next)
      setSaveStatus(success ? "saved" : "error")
      if (success) {
        persistedRef.current = next
      } else {
        toast({
          title: tToasts("updateFailedTitle"),
          description: tToasts("metadataUpdateFailedDescription"),
          variant: "destructive",
        })
      }
    },
    [thesis, updateThesisMetadata, setSaveStatus, toast, tToasts]
  )

  const setField = (field: keyof PublicationFields, value: string) => {
    setDraft({ base: metadata, fields: { ...fields, [field]: value } })
  }

  const commitField = (field: keyof PublicationFields, value: string) => {
    const next = { ...fields, [field]: value }
    setDraft({ base: metadata, fields: next })
    persist(next).catch(() => {})
  }

  if (thesis == null) return null

  return (
    <FieldSet>
      <FieldLegend>{t("sectionPublication")}</FieldLegend>

      <Field>
        <FieldLabel htmlFor="thesis-advisor">{t("advisorLabel")}</FieldLabel>
        <Input
          id="thesis-advisor"
          placeholder={t("advisorPlaceholder")}
          value={fields.advisor}
          onBlur={() => {
            persist(fields).catch(() => {})
          }}
          onChange={(e) => {
            setField("advisor", e.target.value)
          }}
        />
        <FieldDescription>{t("advisorDescription")}</FieldDescription>
      </Field>

      <Field>
        <FieldLabel htmlFor="thesis-doi">{t("doiLabel")}</FieldLabel>
        <Input
          id="thesis-doi"
          placeholder={t("doiPlaceholder")}
          value={fields.doi}
          onBlur={() => {
            persist(fields).catch(() => {})
          }}
          onChange={(e) => {
            setField("doi", e.target.value)
          }}
        />
        <FieldDescription>{t("doiDescription")}</FieldDescription>
      </Field>

      <div className="grid grid-cols-3 gap-4">
        <Field>
          <FieldLabel htmlFor="thesis-defense-year">{t("defenseYearLabel")}</FieldLabel>
          <Input
            id="thesis-defense-year"
            inputMode="numeric"
            placeholder={t("defenseYearPlaceholder")}
            value={fields.defense_year}
            onBlur={() => {
              persist(fields).catch(() => {})
            }}
            onChange={(e) => {
              setField("defense_year", e.target.value)
            }}
          />
        </Field>

        <DatePartSelect
          id="thesis-defense-month"
          label={t("defenseMonthLabel")}
          value={fields.defense_month}
          values={MONTH_VALUES}
          onCommit={(value) => {
            commitField("defense_month", value)
          }}
        />

        <DatePartSelect
          id="thesis-defense-day"
          label={t("defenseDayLabel")}
          value={fields.defense_day}
          values={DAY_VALUES}
          onCommit={(value) => {
            commitField("defense_day", value)
          }}
        />
      </div>
    </FieldSet>
  )
}

const DatePartSelect = ({
  id,
  label,
  value,
  values,
  onCommit,
}: {
  id: string
  label: string
  value: string
  values: string[]
  onCommit: (value: string) => void
}) => (
  <Field>
    <FieldLabel htmlFor={id}>{label}</FieldLabel>
    <Select
      value={value.length > 0 ? value : undefined}
      onValueChange={(selected) => {
        onCommit(selected === CLEAR_VALUE ? "" : selected)
      }}
    >
      <SelectTrigger id={id}>
        <SelectValue placeholder="—" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={CLEAR_VALUE}>—</SelectItem>
        {values.map((option) => (
          <SelectItem key={option} value={option}>
            {option}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  </Field>
)
