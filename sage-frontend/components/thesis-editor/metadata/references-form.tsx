"use client"

import { useCallback, useEffect, useMemo, useRef } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { GripVertical } from "lucide-react"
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

const referenceSchema = z.object({
  id: z.string(),
  thesis_id: z.string(),
  cite_key: z.string().min(1, "Cite key is required"),
  entry_type: z.string().min(1, "Entry type is required"),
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

const referencesSchema = z.object({
  references: z.array(referenceSchema),
})

type ReferencesFormData = z.infer<typeof referencesSchema>

export function ReferencesForm() {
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
            message: `Reference ${index + 1}: ${error.cite_key.message}`,
          })
        if (error?.entry_type)
          acc.push({
            type: "references",
            message: `Reference ${index + 1}: ${error.entry_type.message}`,
          })
        return acc
      },
      []
    )
  }, [formErrors.references])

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
              <span className="font-medium">Reference {index + 1}</span>
            </div>
            <ItemActionButtons
              disableRemove={references.length === 1}
              index={index}
              removeTooltip="Remove reference"
              totalItems={references.length}
              onMoveDown={() => moveReference(reference.id, "down")}
              onMoveUp={() => moveReference(reference.id, "up")}
              onRemove={() => removeReference(reference.id)}
            />
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor={`reference-entry-type-${reference.id}`}>Entry Type *</Label>
              <Select
                value={reference.entry_type || ""}
                onValueChange={value => handleReferenceFieldChange(index, "entry_type", value)}
              >
                <SelectTrigger
                  className={entryTypeError ? "border-red-500 focus:border-red-500" : ""}
                >
                  <SelectValue placeholder="Select entry type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="article">Article</SelectItem>
                  <SelectItem value="book">Book</SelectItem>
                  <SelectItem value="inproceedings">Conference Paper</SelectItem>
                  <SelectItem value="incollection">Book Chapter</SelectItem>
                  <SelectItem value="thesis">Thesis</SelectItem>
                  <SelectItem value="techreport">Technical Report</SelectItem>
                  <SelectItem value="misc">Miscellaneous</SelectItem>
                </SelectContent>
              </Select>
              {entryTypeError ? (
                <p className="mt-1 text-sm text-red-500">{entryTypeError.message}</p>
              ) : null}
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-cite-key-${reference.id}`}>Citation Key *</Label>
              <Input
                id={`reference-cite-key-${reference.id}`}
                placeholder="smith2023"
                {...register(`references.${index}.cite_key`)}
                className={citeKeyError ? "border-red-500 focus:border-red-500" : ""}
                onBlur={handleBlur}
              />
              {citeKeyError ? (
                <p className="mt-1 text-sm text-red-500">{citeKeyError.message}</p>
              ) : null}
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-title-${reference.id}`}>Title</Label>
              <Input
                id={`reference-title-${reference.id}`}
                placeholder="Title of the work"
                value={reference.title ?? ""}
                onChange={e => handleReferenceFieldChange(index, "title", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-author-${reference.id}`}>Author</Label>
              <Input
                id={`reference-author-${reference.id}`}
                placeholder="Author Name"
                value={reference.author ?? ""}
                onChange={e => handleReferenceFieldChange(index, "author", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-year-${reference.id}`}>Year</Label>
              <Input
                id={`reference-year-${reference.id}`}
                placeholder="2023"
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
              <Label htmlFor={`reference-journal-${reference.id}`}>Journal</Label>
              <Input
                id={`reference-journal-${reference.id}`}
                placeholder="Journal Name"
                value={reference.journal ?? ""}
                onChange={e => handleReferenceFieldChange(index, "journal", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-volume-${reference.id}`}>Volume</Label>
              <Input
                id={`reference-volume-${reference.id}`}
                placeholder="Volume number"
                value={reference.volume ?? ""}
                onChange={e => handleReferenceFieldChange(index, "volume", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-number-${reference.id}`}>Number</Label>
              <Input
                id={`reference-number-${reference.id}`}
                placeholder="Issue number"
                value={reference.number ?? ""}
                onChange={e => handleReferenceFieldChange(index, "number", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-pages-${reference.id}`}>Pages</Label>
              <Input
                id={`reference-pages-${reference.id}`}
                placeholder="1-10"
                value={reference.pages ?? ""}
                onChange={e => handleReferenceFieldChange(index, "pages", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-publisher-${reference.id}`}>Publisher</Label>
              <Input
                id={`reference-publisher-${reference.id}`}
                placeholder="Publisher Name"
                value={reference.publisher ?? ""}
                onChange={e => handleReferenceFieldChange(index, "publisher", e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor={`reference-booktitle-${reference.id}`}>Book Title</Label>
              <Input
                id={`reference-booktitle-${reference.id}`}
                placeholder="Conference or book title"
                value={reference.booktitle ?? ""}
                onChange={e => handleReferenceFieldChange(index, "booktitle", e.target.value)}
              />
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-url-${reference.id}`}>URL</Label>
              <Input
                id={`reference-url-${reference.id}`}
                placeholder="https://example.com"
                type="url"
                value={reference.url ?? ""}
                onChange={e => handleReferenceFieldChange(index, "url", e.target.value)}
              />
            </div>

            <div className="col-span-full space-y-2">
              <Label htmlFor={`reference-note-${reference.id}`}>Note</Label>
              <Textarea
                id={`reference-note-${reference.id}`}
                placeholder="Additional notes or comments"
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
      <AddItemButton label="Add Reference" tooltip="Add a new reference" onClick={addReference} />
    </div>
  )
}
