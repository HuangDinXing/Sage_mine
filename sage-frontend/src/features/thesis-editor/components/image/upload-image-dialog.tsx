"use client"

import { useCallback, useMemo, useState } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { Loader2, Upload } from "lucide-react"
import { useTranslations } from "next-intl"
import { useForm, useWatch } from "react-hook-form"
import { z } from "zod"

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
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"

import type { UseFormReturn } from "react-hook-form"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeUploadImageSchema = (t: TranslateFn) =>
  z.object({
    file: z.instanceof(File, { message: t("selectImageFile") }),
    alt: z.string().min(1, t("altTextRequired")),
  })

type UploadImageFormData = z.infer<ReturnType<typeof makeUploadImageSchema>>

export const UploadImageDialog = () => {
  const t = useTranslations("thesisEditor.modes")
  const tValidation = useTranslations("validation")
  const uploadImageSchema = useMemo(() => makeUploadImageSchema(tValidation), [tValidation])
  const { thesis } = useThesisDataContext()
  const { createImage, isCreateLoading } = useImagesApi()
  const [open, setOpen] = useState(false)

  const form = useForm<UploadImageFormData>({
    resolver: zodResolver(uploadImageSchema),
    defaultValues: {
      alt: "",
    },
    mode: "onBlur",
  })

  const selectedFile = useWatch({ control: form.control, name: "file" }) as File | undefined

  const handleFileSelection = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0]
      if (file === undefined) return

      form.setValue("file", file)
      form.trigger("file").catch(() => undefined)
    },
    [form]
  )

  const handleSubmit = useCallback(
    async (data: UploadImageFormData) => {
      if (thesis === null || thesis.id === "") return

      const success = await createImage({
        file: data.file,
        alt: data.alt,
        thesis_id: thesis.id,
      })

      if (!success) return

      form.reset()
      setOpen(false)
    },
    [createImage, form, thesis]
  )

  const handleClose = useCallback(() => {
    form.reset()
    setOpen(false)
  }, [form])

  const isFormValid = form.formState.isValid && selectedFile !== undefined

  if (thesis === null || thesis.id === "") {
    return null
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          <Upload className="mr-2 h-4 w-4" />
          {t("uploadImage")}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{t("uploadImage")}</DialogTitle>
          <DialogDescription>{t("uploadImageDescription")}</DialogDescription>
        </DialogHeader>
        <UploadImageForm
          form={form}
          isCreateLoading={isCreateLoading}
          isFormValid={isFormValid}
          selectedFile={selectedFile}
          onClose={handleClose}
          onFileChange={handleFileSelection}
          onSubmit={form.handleSubmit(handleSubmit)}
        />
      </DialogContent>
    </Dialog>
  )
}

interface UploadImageFormProps {
  form: UseFormReturn<UploadImageFormData>
  selectedFile: File | undefined
  isCreateLoading: boolean
  isFormValid: boolean
  onFileChange: (e: React.ChangeEvent<HTMLInputElement>) => void
  onSubmit: (e: React.FormEvent<HTMLFormElement>) => void
  onClose: () => void
}

const UploadImageForm = ({
  form,
  selectedFile,
  isCreateLoading,
  isFormValid,
  onFileChange,
  onSubmit,
  onClose,
}: UploadImageFormProps) => {
  const t = useTranslations("thesisEditor.modes")
  const tShared = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
  const { errors } = form.formState

  return (
    <form className="space-y-4 py-4" onSubmit={onSubmit}>
      <div className="space-y-2">
        <Label htmlFor="image-upload">{t("selectImageFile")}</Label>
        <Input
          accept="image/*"
          className="cursor-pointer"
          id="image-upload"
          type="file"
          onChange={onFileChange}
        />
        {errors.file != null ? <p className="text-sm text-red-500">{errors.file.message}</p> : null}
      </div>
      <div className="space-y-2">
        <Label htmlFor="upload-alt">{tShared("altTextLabel")}</Label>
        <Input
          id="upload-alt"
          placeholder={t("imageAltPlaceholder")}
          {...form.register("alt")}
          className={errors.alt != null ? "border-red-500 focus:border-red-500" : ""}
        />
        {errors.alt != null ? <p className="text-sm text-red-500">{errors.alt.message}</p> : null}
      </div>
      {selectedFile !== undefined ? (
        <div className="mt-4 text-sm text-muted-foreground">
          {t("selectedFile", { name: selectedFile.name })}
        </div>
      ) : null}
      <div className="mt-4 flex justify-end gap-2">
        <Button disabled={isCreateLoading} type="button" variant="outline" onClick={onClose}>
          {tCommon("cancel")}
        </Button>
        <Button disabled={!isFormValid || isCreateLoading} type="submit">
          {isCreateLoading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {t("uploading")}
            </>
          ) : (
            <>
              <Upload className="mr-2 h-4 w-4" />
              {t("uploadImage")}
            </>
          )}
        </Button>
      </div>
    </form>
  )
}
