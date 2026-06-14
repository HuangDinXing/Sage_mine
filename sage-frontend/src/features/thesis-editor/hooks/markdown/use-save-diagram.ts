"use client"

import { useCallback, useMemo, useState } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"
import { svgToFile } from "@/features/thesis-editor/lib/markdown/svg-to-png"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeSaveDiagramSchema = (t: TranslateFn) =>
  z.object({
    alt: z.string().min(1, t("altTextRequired")),
  })

export type SaveDiagramFormData = z.infer<ReturnType<typeof makeSaveDiagramSchema>>

export type SaveDiagramForm = ReturnType<typeof useForm<SaveDiagramFormData>>

interface UseSaveDiagram {
  form: SaveDiagramForm
  open: boolean
  setOpen: (open: boolean) => void
  isCreateLoading: boolean
  submit: (data: SaveDiagramFormData) => Promise<void>
  close: () => void
}

// Owns the "save rendered diagram as an image" flow: alt-text form, dialog open
// state, and rasterizing the current SVG into a thesis image.
export const useSaveDiagram = (svgContent: string): UseSaveDiagram => {
  const tValidation = useTranslations("validation")
  const schema = useMemo(() => makeSaveDiagramSchema(tValidation), [tValidation])
  const [open, setOpen] = useState(false)

  const { thesis } = useThesisDataContext()
  const { createImage, isCreateLoading } = useImagesApi()

  const form = useForm<SaveDiagramFormData>({
    resolver: zodResolver(schema),
    defaultValues: { alt: "" },
    mode: "onBlur",
  })

  const submit = useCallback(
    async (data: SaveDiagramFormData) => {
      const thesisId = thesis?.id ?? ""
      if (thesisId === "" || svgContent === "") return

      try {
        const file = await svgToFile(svgContent, `${data.alt}.png`)
        const success = await createImage({ file, alt: data.alt, thesis_id: thesisId })
        if (success) {
          form.reset()
          setOpen(false)
        }
      } catch (err) {
        console.error("Failed to save diagram:", err)
      }
    },
    [createImage, form, svgContent, thesis?.id]
  )

  const close = useCallback(() => {
    form.reset()
    setOpen(false)
  }, [form])

  return { form, open, setOpen, isCreateLoading, submit, close }
}
