"use client"

import { useCallback, useEffect, useMemo } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { GripVertical } from "lucide-react"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { AddItemButton } from "@/components/thesis-editor/metadata/add-item-button"
import { ItemActionButtons } from "@/components/thesis-editor/metadata/item-action-buttons"
import { MetadataSection } from "@/components/thesis-editor/metadata/metadata-section"
import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { DraggableList } from "@/components/ui/draggable-list"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useValidationStore } from "@/store"
import type { Keyword } from "@/types/models"

const keywordSchema = z.object({
  id: z.string(),
  thesis_id: z.string(),
  name: z.string().min(1, "Name is required"),
})

const keywordsSchema = z.object({
  keywords: z.array(keywordSchema),
})

type KeywordsFormData = z.infer<typeof keywordsSchema>

export function KeywordsForm() {
  const { thesis, addKeyword, removeKeyword, moveKeyword, updateKeywords } = useThesisDataContext()
  const { setErrors, clearErrors } = useValidationStore()

  const keywords = useMemo(() => thesis?.keywords ?? [], [thesis?.keywords])

  const {
    register,
    formState: { errors: formErrors },
    reset,
    getValues,
    trigger,
  } = useForm<KeywordsFormData>({
    resolver: zodResolver(keywordsSchema),
    defaultValues: { keywords },
    mode: "onBlur",
  })

  useEffect(() => {
    reset({ keywords })
    trigger()
  }, [keywords, reset, trigger])

  const handleBlur = useCallback(async () => {
    await trigger()

    const currentValues = getValues("keywords")

    if (JSON.stringify(currentValues) !== JSON.stringify(keywords)) {
      updateKeywords(currentValues)
    }
  }, [getValues, keywords, updateKeywords, trigger])

  const keywordsErrors = useMemo(() => {
    if (!formErrors.keywords?.length || !Array.isArray(formErrors.keywords)) {
      return []
    }

    return formErrors.keywords.reduce((acc: { type: string; message: string }[], error, index) => {
      if (error?.name)
        acc.push({ type: "keywords", message: `Keyword ${index + 1}: ${error.name.message}` })
      return acc
    }, [])
  }, [formErrors.keywords])

  useEffect(() => {
    // 清除之前的 keywords 错误
    clearErrors("keywords")

    // 如果有新的 keywords 错误，设置它们
    if (keywordsErrors.length > 0) {
      const allErrors = useValidationStore.getState().errors
      const otherErrors = allErrors.filter(e => e.type !== "keywords")
      setErrors([...otherErrors, ...keywordsErrors])
    }
  }, [keywordsErrors, clearErrors, setErrors])

  const renderKeywordItem = useCallback(
    (keyword: Keyword, index: number) => {
      const nameError = formErrors.keywords?.[index]?.name

      return (
        <div className="space-y-2 rounded-md border p-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <GripVertical className="h-4 w-4 cursor-move text-muted-foreground" />
              <span className="font-medium">Keyword {index + 1}</span>
            </div>
            <ItemActionButtons
              disableRemove={keywords.length === 1}
              index={index}
              removeTooltip="Remove keyword"
              totalItems={keywords.length}
              onMoveDown={() => moveKeyword(keyword.id, "down")}
              onMoveUp={() => moveKeyword(keyword.id, "up")}
              onRemove={() => removeKeyword(keyword.id)}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor={`keyword-name-${keyword.id}`}>Keyword *</Label>
            <Input
              id={`keyword-name-${keyword.id}`}
              placeholder="Enter keyword"
              {...register(`keywords.${index}.name`)}
              className={nameError ? "border-red-500 focus:border-red-500" : ""}
              onBlur={handleBlur}
            />
            {nameError ? <p className="mt-1 text-sm text-red-500">{nameError.message}</p> : null}
          </div>
        </div>
      )
    },
    [formErrors.keywords, keywords.length, register, moveKeyword, removeKeyword, handleBlur]
  )

  const errorCount = useMemo(() => {
    if (!formErrors.keywords?.length || !Array.isArray(formErrors.keywords)) return 0

    return formErrors.keywords.filter(error => error?.name).length
  }, [formErrors.keywords])

  return (
    <MetadataSection errorCount={errorCount} title="Keywords" value="keywords">
      <DraggableList
        className="space-y-2"
        getItemId={keyword => keyword.id}
        items={keywords}
        renderItem={renderKeywordItem}
        onItemsReorder={updateKeywords}
      />
      <AddItemButton label="Add Keyword" tooltip="Add a new keyword" onClick={addKeyword} />
    </MetadataSection>
  )
}
