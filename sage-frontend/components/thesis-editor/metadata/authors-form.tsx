"use client"

import { useCallback, useEffect, useMemo } from "react"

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
import { useValidationStore } from "@/store"
import type { Author } from "@/types/models"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeAuthorsSchema = (t: TranslateFn) =>
  z.object({
    authors: z.array(
      z.object({
        id: z.string(),
        thesis_id: z.string(),
        name: z.string().min(1, t("nameRequired")),
        email: z.string().email(t("invalidEmail")).optional().or(z.literal("")),
      })
    ),
  })

type AuthorsFormData = z.infer<ReturnType<typeof makeAuthorsSchema>>

export function AuthorsForm() {
  const t = useTranslations("thesisEditor.metadata")
  const tValidation = useTranslations("validation")
  const authorsSchema = useMemo(() => makeAuthorsSchema(tValidation), [tValidation])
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
        acc.push({
          type: "authors",
          message: tValidation("authorPrefix", { n: index + 1, message: error.name.message ?? "" }),
        })
      if (error?.email)
        acc.push({
          type: "authors",
          message: tValidation("authorPrefix", {
            n: index + 1,
            message: error.email.message ?? "",
          }),
        })
      return acc
    }, [])
  }, [formErrors.authors, tValidation])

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
              <span className="font-medium">{t("authorN", { n: index + 1 })}</span>
            </div>
            <ItemActionButtons
              disableRemove={authors.length === 1}
              index={index}
              removeTooltip={t("removeAuthor")}
              totalItems={authors.length}
              onMoveDown={() => moveAuthor(author.id, "down")}
              onMoveUp={() => moveAuthor(author.id, "up")}
              onRemove={() => removeAuthor(author.id)}
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor={`author-name-${author.id}`}>{t("nameLabel")}</Label>
            <Input
              id={`author-name-${author.id}`}
              placeholder={t("authorNamePlaceholder")}
              {...register(`authors.${index}.name`)}
              className={nameError ? "border-red-500 focus:border-red-500" : ""}
              onBlur={handleBlur}
            />
            {nameError ? <p className="mt-1 text-sm text-red-500">{nameError.message}</p> : null}
          </div>

          <div className="space-y-2">
            <Label htmlFor={`author-email-${author.id}`}>{t("emailLabel")}</Label>
            <Input
              id={`author-email-${author.id}`}
              placeholder={t("authorEmailPlaceholder")}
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
    [formErrors.authors, authors.length, register, moveAuthor, removeAuthor, handleBlur, t]
  )

  return (
    <div className="space-y-4">
      <DraggableList
        className="space-y-2"
        getItemId={author => author.id}
        items={authors}
        renderItem={renderAuthorItem}
        onItemsReorder={updateAuthors}
      />
      <AddItemButton label={t("addAuthor")} tooltip={t("addAuthorTooltip")} onClick={addAuthor} />
    </div>
  )
}
