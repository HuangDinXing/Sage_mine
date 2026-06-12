"use client"

import { useCallback, useEffect, useMemo } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useValidationStore } from "@/store"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeTitleSchema = (t: TranslateFn) =>
  z.object({
    title: z.string().min(1, t("titleRequired")),
  })

type TitleFormData = z.infer<ReturnType<typeof makeTitleSchema>>

export function TitleForm() {
  const t = useTranslations("thesisEditor.metadata")
  const tValidation = useTranslations("validation")
  const titleSchema = useMemo(() => makeTitleSchema(tValidation), [tValidation])
  const { thesis, setTitle } = useThesisDataContext()
  const { setErrors, clearErrors } = useValidationStore()

  const title = useMemo(() => thesis?.title ?? "", [thesis?.title])

  const {
    register,
    formState: { errors: formErrors },
    reset,
    getValues,
    trigger,
  } = useForm<TitleFormData>({
    resolver: zodResolver(titleSchema),
    defaultValues: { title },
    mode: "onBlur",
  })

  useEffect(() => {
    reset({ title })
    trigger()
  }, [title, reset, trigger])

  const handleBlur = useCallback(async () => {
    await trigger()

    const currentValues = getValues("title")

    if (currentValues !== title) {
      setTitle(currentValues)
    }
  }, [getValues, title, setTitle, trigger])

  const titleErrors = useMemo(() => {
    if (!formErrors.title) return []
    return [
      {
        type: "title",
        message: tValidation("titlePrefix", { message: formErrors.title.message ?? "" }),
      },
    ]
  }, [formErrors.title, tValidation])

  useEffect(() => {
    // 清除之前的 title 错误
    clearErrors("title")

    // 如果有新的 title 错误，设置它们
    if (titleErrors.length > 0) {
      const allErrors = useValidationStore.getState().errors
      const otherErrors = allErrors.filter(e => e.type !== "title")
      setErrors([...otherErrors, ...titleErrors])
    }
  }, [titleErrors, clearErrors, setErrors])

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <Label htmlFor="title">{t("titleLabel")}</Label>
      </div>
      <div className="space-y-2">
        <Input
          id="title"
          placeholder={t("titlePlaceholder")}
          {...register("title")}
          className={formErrors.title ? "border-red-500 focus:border-red-500" : ""}
          onBlur={handleBlur}
        />
        {formErrors.title ? (
          <p className="mt-1 text-sm text-red-500">{formErrors.title.message}</p>
        ) : null}
      </div>
    </div>
  )
}
