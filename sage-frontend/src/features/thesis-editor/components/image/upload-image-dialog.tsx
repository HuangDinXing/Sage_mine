"use client"

import { useCallback, useMemo, useState } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { Loader2, Upload } from "lucide-react"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeUploadImageSchema = (t: TranslateFn) =>
  z.object({
    file: z.instanceof(File, { message: t("selectImageFile") }),
    alt: z.string().min(1, t("altTextRequired")),
  })

type UploadImageFormData = z.infer<ReturnType<typeof makeUploadImageSchema>>

export const UploadImageDialog = () => {
  const t = useTranslations("thesisEditor.modes")
  const tShared = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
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

  const handleFileSelection = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0]
      if (!file) return

      form.setValue("file", file)
      form.trigger("file")
    },
    [form]
  )

  const handleSubmit = useCallback(
    async (data: UploadImageFormData) => {
      if (!thesis?.id) return

      const success = await createImage({
        file: data.file,
        alt: data.alt,
        thesis_id: thesis.id,
      })

      if (!success) return

      form.reset()
      setOpen(false)
    },
    [createImage, form, thesis?.id]
  )

  const handleClose = useCallback(() => {
    form.reset()
    setOpen(false)
  }, [form])

  if (!thesis?.id) {
    return null
  }

  const selectedFile = form.watch("file") as File | undefined
  const isFormValid = form.formState.isValid && selectedFile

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
        </DialogHeader>
        <form className="space-y-4 py-4" onSubmit={form.handleSubmit(handleSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="image-upload">{t("selectImageFile")}</Label>
            <Input
              accept="image/*"
              className="cursor-pointer"
              id="image-upload"
              type="file"
              onChange={handleFileSelection}
            />
            {form.formState.errors.file ? (
              <p className="text-sm text-red-500">{form.formState.errors.file.message}</p>
            ) : null}
          </div>
          <div className="space-y-2">
            <Label htmlFor="upload-alt">{tShared("altTextLabel")}</Label>
            <Input
              id="upload-alt"
              placeholder={t("imageAltPlaceholder")}
              {...form.register("alt")}
              className={form.formState.errors.alt ? "border-red-500 focus:border-red-500" : ""}
            />
            {form.formState.errors.alt ? (
              <p className="text-sm text-red-500">{form.formState.errors.alt.message}</p>
            ) : null}
          </div>
          {selectedFile ? (
            <div className="mt-4 text-sm text-muted-foreground">
              {t("selectedFile", { name: selectedFile.name })}
            </div>
          ) : null}
          <div className="mt-4 flex justify-end gap-2">
            <Button
              disabled={isCreateLoading}
              type="button"
              variant="outline"
              onClick={handleClose}
            >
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
      </DialogContent>
    </Dialog>
  )
}
