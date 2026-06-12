"use client"

import { useCallback, useEffect, useMemo, useRef } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { GripVertical } from "lucide-react"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { AddItemButton } from "@/components/thesis-editor/metadata/add-item-button"
import { ItemActionButtons } from "@/components/thesis-editor/metadata/item-action-buttons"
import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { DraggableList } from "@/components/ui/draggable-list"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { useThesisStore, useValidationStore } from "@/store"
import type { Reference } from "@/types/models"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeReferenceSchema = (t: TranslateFn) =>
  z.object({
    id: z.string(),
    thesis_id: z.string(),
    cite_key: z.string().min(1, t("citeKeyRequired")),
    entry_type: z.string().min(1, t("entryTypeRequired")),
    title: z.string().optional(),
    author: z.string().optional(),
    year: z.number().optional(),
    journal: z.string().optional(),
    volume: z.string().optional(),
    number: z.string().optional(),
    pages: z.string().optional(),
    publisher: z.string().optional(),
    booktitle: z.string().optional(),
    url: z.string().optional(),
    note: z.string().optional(),
  })

const makeReferencesSchema = (t: TranslateFn) =>
  z.object({
    references: z.array(makeReferenceSchema(t)),
  })

type ReferencesFormData = z.infer<ReturnType<typeof makeReferencesSchema>>

export function ReferencesForm() {
  const t = useTranslations("thesisEditor.metadata")
  const tValidation = useTranslations("validation")
  const referencesSchema = useMemo(() => makeReferencesSchema(tValidation), [tValidation])
  const { thesis, addReference, removeReference, moveReference, updateReferences } =
    useThesisDataContext()
  const { setErrors, clearErrors } = useValidationStore()

  const references = useMemo(() => thesis?.references ?? [], [thesis?.references])

  const previousCiteKeys = useRef<Record<string, string>>({})

  useEffect(() => {
    const keyMap: Record<string, string> = {}
    for (const ref of references) {
      keyMap[ref.id] = previousCiteKeys.current[ref.id] || ref.cite_key
    }
    previousCiteKeys.current = keyMap
  }, [references])

  const replaceCiteKeyInContent = useCallback((oldKey: string, newKey: string) => {
    if (!oldKey || !newKey || oldKey === newKey) return

    // Read latest content directly from the store to avoid stale closures
    const { currentThesis } = useThesisStore.getState()
    const currentContent = currentThesis?.content
    if (!currentContent) return

    const escapedOldKey = oldKey.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
    const regex = new RegExp(`\\[@${escapedOldKey}\\]`, "g")
    const updatedContent = currentContent.replace(regex, `[@${newKey}]`)

    if (updatedContent !== currentContent) {
      useThesisStore.getState().setContent(updatedContent)
    }
  }, [])

  const {
    register,
    formState: { errors: formErrors },
    reset,
    getValues,
    trigger,
    setValue,
  } = useForm<ReferencesFormData>({
    resolver: zodResolver(referencesSchema),
    defaultValues: { references },
    mode: "onBlur",
  })

  useEffect(() => {
    reset({ references })
    trigger()
  }, [references, reset, trigger])

  const handleBlur = useCallback(async () => {
    await trigger()

    const currentValues = getValues("references")

    if (JSON.stringify(currentValues) !== JSON.stringify(references)) {
      for (const currentRef of currentValues) {
        const oldKey = previousCiteKeys.current[currentRef.id]
        if (oldKey && oldKey !== currentRef.cite_key && currentRef.cite_key.trim()) {
          replaceCiteKeyInContent(oldKey, currentRef.cite_key)
          previousCiteKeys.current[currentRef.id] = currentRef.cite_key
        }
      }

      updateReferences(currentValues)
    }
  }, [getValues, references, updateReferences, trigger])

  const referencesErrors = useMemo(() => {
    if (!formErrors.references?.length || !Array.isArray(formErrors.references)) {
      return []
    }

    return formErrors.references.reduce(
      (acc: { type: string; message: string }[], error, index) => {
        if (error?.cite_key)
          acc.push({
            type: "references",
            message: tValidation("referencePrefix", {
              n: index + 1,
              message: error.cite_key.message ?? "",
            }),
          })
        if (error?.entry_type)
          acc.push({
            type: "references",
            message: tValidation("referencePrefix", {
              n: index + 1,
              message: error.entry_type.message ?? "",
            }),
          })
        return acc
      },
      []
    )
  }, [formErrors.references, tValidation])

  useEffect(() => {
    // 清除之前的 references 错误
    clearErrors("references")

    // 如果有新的 references 错误，设置它们
    if (referencesErrors.length > 0) {
      const allErrors = useValidationStore.getState().errors
      const otherErrors = allErrors.filter(e => e.type !== "references")
      setErrors([...otherErrors, ...referencesErrors])
    }
  }, [referencesErrors, clearErrors, setErrors])

  const handleReferenceFieldChange = useCallback(
    (index: number, field: keyof Reference, value: string | number | undefined) => {
      const currentValues = getValues("references")
      const updatedReferences = [...currentValues]
      updatedReferences[index] = { ...updatedReferences[index], [field]: value }
      setValue("references", updatedReferences)
      handleBlur()
    },
    [getValues, setValue, handleBlur]
  )

  const renderReferenceItem = useCallback(
    (reference: Reference, index: number) => {
      const citeKeyError = formErrors.references?.[index]?.cite_key
      const entryTypeError = formErrors.references?.[index]?.entry_type

      return (
        <div className="space-y-2 rounded-md border p-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <GripVertical className="h-4 w-4 cursor-move text-muted-foreground" />
              <span className="font-medium">{t("referenceN", { n: index + 1 })}</span>
            </div>
            <ItemActionButtons
              disableRemove={references.length === 1}
              index={index}
              removeTooltip={t("removeReference")}
              totalItems={references.length}
              onMoveDown={() => moveReference(reference.id, "down")}
              onMoveUp={() => moveReference(reference.id, "up")}
              onRemove={() => removeReference(reference.id)}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor={`reference-entry-type-${reference.id}`}>{t("entryTypeLabel")}</Label>
              <Select
                value={reference.entry_type || ""}
                onValueChange={value => handleReferenceFieldChange(index, "entry_type", value)}
              >
                <SelectTrigger
                  className={entryTypeError ? "border-red-500 focus:border-red-500" : ""}
                >
                  <SelectValue placeholder={t("selectEntryType")} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="article">{t("entryTypeArticle")}</SelectItem>
                  <SelectItem value="book">{t("entryTypeBook")}</SelectItem>
                  <SelectItem value="inproceedings">{t("entryTypeInproceedings")}</SelectItem>
                  <SelectItem value="incollection">{t("entryTypeIncollection")}</SelectItem>
                  <SelectItem value="thesis">{t("entryTypeThesis")}</SelectItem>
                  <SelectItem value="techreport">{t("entryTypeTechreport")}</SelectItem>
                  <SelectItem value="misc">{t("entryTypeMisc")}</SelectItem>
                </SelectContent>
              </Select>
              {entryTypeError ? (
                <p className="mt-1 text-sm text-red-500">{entryTypeError.message}</p>
              ) : null}
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-cite-key-${reference.id}`}>{t("citeKeyLabel")}</Label>
              <Input
                id={`reference-cite-key-${reference.id}`}
                placeholder={t("citeKeyPlaceholder")}
                {...register(`references.${index}.cite_key`)}
                className={citeKeyError ? "border-red-500 focus:border-red-500" : ""}
                onBlur={handleBlur}
              />
              {citeKeyError ? (
                <p className="mt-1 text-sm text-red-500">{citeKeyError.message}</p>
              ) : null}
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-title-${reference.id}`}>{t("refTitleLabel")}</Label>
              <Input
                id={`reference-title-${reference.id}`}
                placeholder={t("refTitlePlaceholder")}
                value={reference.title ?? ""}
                onChange={e => handleReferenceFieldChange(index, "title", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-author-${reference.id}`}>{t("refAuthorLabel")}</Label>
              <Input
                id={`reference-author-${reference.id}`}
                placeholder={t("authorNamePlaceholder")}
                value={reference.author ?? ""}
                onChange={e => handleReferenceFieldChange(index, "author", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-year-${reference.id}`}>{t("yearLabel")}</Label>
              <Input
                id={`reference-year-${reference.id}`}
                placeholder={t("yearPlaceholder")}
                type="number"
                value={reference.year ?? ""}
                onChange={e =>
                  handleReferenceFieldChange(
                    index,
                    "year",
                    e.target.value ? parseInt(e.target.value, 10) : undefined
                  )
                }
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-journal-${reference.id}`}>{t("journalLabel")}</Label>
              <Input
                id={`reference-journal-${reference.id}`}
                placeholder={t("journalPlaceholder")}
                value={reference.journal ?? ""}
                onChange={e => handleReferenceFieldChange(index, "journal", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-volume-${reference.id}`}>{t("volumeLabel")}</Label>
              <Input
                id={`reference-volume-${reference.id}`}
                placeholder={t("volumePlaceholder")}
                value={reference.volume ?? ""}
                onChange={e => handleReferenceFieldChange(index, "volume", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-number-${reference.id}`}>{t("numberLabel")}</Label>
              <Input
                id={`reference-number-${reference.id}`}
                placeholder={t("numberPlaceholder")}
                value={reference.number ?? ""}
                onChange={e => handleReferenceFieldChange(index, "number", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-pages-${reference.id}`}>{t("pagesLabel")}</Label>
              <Input
                id={`reference-pages-${reference.id}`}
                placeholder={t("pagesPlaceholder")}
                value={reference.pages ?? ""}
                onChange={e => handleReferenceFieldChange(index, "pages", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-publisher-${reference.id}`}>{t("publisherLabel")}</Label>
              <Input
                id={`reference-publisher-${reference.id}`}
                placeholder={t("publisherPlaceholder")}
                value={reference.publisher ?? ""}
                onChange={e => handleReferenceFieldChange(index, "publisher", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-booktitle-${reference.id}`}>{t("booktitleLabel")}</Label>
              <Input
                id={`reference-booktitle-${reference.id}`}
                placeholder={t("booktitlePlaceholder")}
                value={reference.booktitle ?? ""}
                onChange={e => handleReferenceFieldChange(index, "booktitle", e.target.value)}
              />
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-url-${reference.id}`}>{t("urlLabel")}</Label>
              <Input
                id={`reference-url-${reference.id}`}
                placeholder={t("urlPlaceholder")}
                type="url"
                value={reference.url ?? ""}
                onChange={e => handleReferenceFieldChange(index, "url", e.target.value)}
              />
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-note-${reference.id}`}>{t("noteLabel")}</Label>
              <Textarea
                id={`reference-note-${reference.id}`}
                placeholder={t("notePlaceholder")}
                value={reference.note ?? ""}
                onChange={e => handleReferenceFieldChange(index, "note", e.target.value)}
              />
            </div>
          </div>
        </div>
      )
    },
    [
      formErrors.references,
      references.length,
      register,
      handleBlur,
      moveReference,
      removeReference,
      handleReferenceFieldChange,
      t,
    ]
  )

  return (
    <div className="space-y-4">
      <DraggableList
        className="space-y-2"
        getItemId={reference => reference.id}
        items={references}
        renderItem={renderReferenceItem}
        onItemsReorder={updateReferences}
      />
      <AddItemButton
        label={t("addReference")}
        tooltip={t("addReferenceTooltip")}
        onClick={addReference}
      />
    </div>
  )
}
