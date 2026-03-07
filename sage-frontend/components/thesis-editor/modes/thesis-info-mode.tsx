"use client"

import { useCallback, useEffect, useMemo, useRef } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { useValidationStore } from "@/store"

function resizeTextarea(el: HTMLTextAreaElement | null) {
  if (!el) return
  el.style.height = "auto"
  el.style.height = `${el.scrollHeight}px`
}

const thesisInfoSchema = z.object({
  title: z.string().min(1, "Title is required"),
  abstract: z.string(),
  acknowledgement: z.string(),
})

type ThesisInfoFormData = z.infer<typeof thesisInfoSchema>

export function ThesisInfoMode() {
  const { thesis, setTitle, setAbstract, setAcknowledgement } = useThesisDataContext()
  const { setErrors, clearErrors } = useValidationStore()

  const abstractRef = useRef<HTMLTextAreaElement>(null)
  const acknowledgementRef = useRef<HTMLTextAreaElement>(null)

  const defaultValues = useMemo(
    () => ({
      title: thesis?.title ?? "",
      abstract: thesis?.abstract ?? "",
      acknowledgement: thesis?.acknowledgement ?? "",
    }),
    [thesis?.title, thesis?.abstract, thesis?.acknowledgement]
  )

  const {
    register,
    formState: { errors: formErrors },
    reset,
    getValues,
    trigger,
  } = useForm<ThesisInfoFormData>({
    resolver: zodResolver(thesisInfoSchema),
    defaultValues,
    mode: "onBlur",
  })

  useEffect(() => {
    reset(defaultValues)
    trigger()
  }, [defaultValues, reset, trigger])

  // Resize after values are populated
  useEffect(() => {
    resizeTextarea(abstractRef.current)
    resizeTextarea(acknowledgementRef.current)
  }, [defaultValues])

  const handleBlur = useCallback(
    async (field: keyof ThesisInfoFormData) => {
      await trigger(field)
      const currentValue = getValues(field)

      switch (field) {
        case "title":
          if (currentValue !== (thesis?.title ?? "")) setTitle(currentValue)
          break
        case "abstract":
          if (currentValue !== (thesis?.abstract ?? "")) setAbstract(currentValue)
          break
        case "acknowledgement":
          if (currentValue !== (thesis?.acknowledgement ?? "")) setAcknowledgement(currentValue)
          break
      }
    },
    [getValues, thesis, setTitle, setAbstract, setAcknowledgement, trigger]
  )

  const titleErrors = useMemo(() => {
    if (!formErrors.title) return []
    return [{ type: "title", message: `Title: ${formErrors.title.message}` }]
  }, [formErrors.title])

  useEffect(() => {
    clearErrors("title")
    if (titleErrors.length > 0) {
      const allErrors = useValidationStore.getState().errors
      const otherErrors = allErrors.filter(e => e.type !== "title")
      setErrors([...otherErrors, ...titleErrors])
    }
  }, [titleErrors, clearErrors, setErrors])

  const { ref: abstractRegRef, ...abstractProps } = register("abstract")
  const { ref: ackRegRef, ...ackProps } = register("acknowledgement")

  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl py-12 text-center">
          <p className="text-muted-foreground">No thesis loaded</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="space-y-2">
          <Label htmlFor="title">Title *</Label>
          <Input
            id="title"
            placeholder="Enter thesis title"
            {...register("title")}
            className={formErrors.title ? "border-red-500 focus:border-red-500" : ""}
            onBlur={() => handleBlur("title")}
          />
          {formErrors.title ? (
            <p className="mt-1 text-sm text-red-500">{formErrors.title.message}</p>
          ) : null}
        </div>

        <div className="space-y-2">
          <Label htmlFor="abstract">Abstract</Label>
          <Textarea
            id="abstract"
            placeholder="Enter thesis abstract"
            rows={8}
            {...abstractProps}
            ref={el => {
              abstractRegRef(el)
              abstractRef.current = el
            }}
            className="resize-none overflow-hidden"
            onInput={e => resizeTextarea(e.currentTarget)}
            onBlur={() => handleBlur("abstract")}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="acknowledgement">Acknowledgement</Label>
          <Textarea
            id="acknowledgement"
            placeholder="Enter acknowledgement"
            rows={8}
            {...ackProps}
            ref={el => {
              ackRegRef(el)
              acknowledgementRef.current = el
            }}
            className="resize-none overflow-hidden"
            onInput={e => resizeTextarea(e.currentTarget)}
            onBlur={() => handleBlur("acknowledgement")}
          />
        </div>
      </div>
    </div>
  )
}
