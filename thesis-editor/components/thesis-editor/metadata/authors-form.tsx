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
import type { Author } from "@/types/models"

const authorSchema = z.object({
  id: z.string(),
  thesis_id: z.string(),
  name: z.string().min(1, "Name is required"),
  email: z.string().email("Invalid email").optional().or(z.literal("")),
})

const authorsSchema = z.object({
  authors: z.array(authorSchema),
})

type AuthorsFormData = z.infer<typeof authorsSchema>

export function AuthorsForm() {
  const { thesis, addAuthor, removeAuthor, moveAuthor, updateAuthors } = useThesisDataContext()
  const { setErrors, clearErrors } = useValidationStore()

  const authors = useMemo(() => thesis?.authors ?? [], [thesis?.authors])

  const {
    register,
    formState: { errors: formErrors },
    reset,
    getValues,
    trigger,
  } = useForm<AuthorsFormData>({
    resolver: zodResolver(authorsSchema),
    defaultValues: { authors },
    mode: "onBlur",
  })

  useEffect(() => {
    reset({ authors })
    trigger()
  }, [authors, reset, trigger])

  const handleBlur = useCallback(async () => {
    await trigger()

    const currentValues = getValues("authors")

    if (JSON.stringify(currentValues) !== JSON.stringify(authors)) {
      updateAuthors(currentValues)
    }
  }, [getValues, authors, updateAuthors])

  const authorsErrors = useMemo(() => {
    if (!formErrors.authors?.length || !Array.isArray(formErrors.authors)) {
      return []
    }

    return formErrors.authors.reduce((acc: { type: string; message: string }[], error, index) => {
      if (error?.name)
        acc.push({ type: "authors", message: `Author ${index + 1}: ${error.name.message}` })
      if (error?.email)
        acc.push({ type: "authors", message: `Author ${index + 1}: ${error.email.message}` })
      return acc
    }, [])
  }, [formErrors.authors])

  useEffect(() => {
    // 清除之前的 authors 错误
    clearErrors("authors")

    // 如果有新的 authors 错误，设置它们
    if (authorsErrors.length > 0) {
      const allErrors = useValidationStore.getState().errors
      const otherErrors = allErrors.filter(e => e.type !== "authors")
      setErrors([...otherErrors, ...authorsErrors])
    }
  }, [authorsErrors, clearErrors, setErrors])

  const renderAuthorItem = useCallback(
    (author: Author, index: number) => {
      const nameError = formErrors.authors?.[index]?.name
      const emailError = formErrors.authors?.[index]?.email

      return (
        <div className="space-y-2 rounded-md border p-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <GripVertical className="h-4 w-4 cursor-move text-muted-foreground" />
              <span className="font-medium">Author {index + 1}</span>
            </div>
            <ItemActionButtons
              disableRemove={authors.length === 1}
              index={index}
              removeTooltip="Remove author"
              totalItems={authors.length}
              onMoveDown={() => moveAuthor(author.id, "down")}
              onMoveUp={() => moveAuthor(author.id, "up")}
              onRemove={() => removeAuthor(author.id)}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor={`author-name-${author.id}`}>Name *</Label>
            <Input
              id={`author-name-${author.id}`}
              placeholder="Author Name"
              {...register(`authors.${index}.name`)}
              className={nameError ? "border-red-500 focus:border-red-500" : ""}
              onBlur={handleBlur}
            />
            {nameError ? <p className="mt-1 text-sm text-red-500">{nameError.message}</p> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor={`author-email-${author.id}`}>Email</Label>
            <Input
              id={`author-email-${author.id}`}
              placeholder="author@example.com"
              type="email"
              {...register(`authors.${index}.email`)}
              className={emailError ? "border-red-500 focus:border-red-500" : ""}
              onBlur={handleBlur}
            />
            {emailError ? <p className="mt-1 text-sm text-red-500">{emailError.message}</p> : null}
          </div>
        </div>
      )
    },
    [formErrors.authors, authors.length, register, moveAuthor, removeAuthor, handleBlur]
  )

  const errorCount = useMemo(() => {
    if (!formErrors.authors?.length || !Array.isArray(formErrors.authors)) return 0

    return formErrors.authors.filter(error => error?.name ?? error?.email).length
  }, [formErrors.authors])

  return (
    <MetadataSection errorCount={errorCount} title="Authors" value="authors">
      <DraggableList
        className="space-y-2"
        getItemId={author => author.id}
        items={authors}
        renderItem={renderAuthorItem}
        onItemsReorder={updateAuthors}
      />
      <AddItemButton label="Add Author" tooltip="Add a new author" onClick={addAuthor} />
    </MetadataSection>
  )
}
