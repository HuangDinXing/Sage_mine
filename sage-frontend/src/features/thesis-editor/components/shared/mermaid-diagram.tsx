"use client"

import { useCallback, useEffect, useMemo, useRef, useState } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { Loader2, Save } from "lucide-react"
import mermaid from "mermaid"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"
import Zoom from "react-medium-image-zoom"
import { z } from "zod"

import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeSaveDiagramSchema = (t: TranslateFn) =>
  z.object({
    alt: z.string().min(1, t("altTextRequired")),
  })

type SaveDiagramFormData = z.infer<ReturnType<typeof makeSaveDiagramSchema>>

export const MermaidDiagram = (props: { source: string; id: string }) => {
  const { source, id } = props
  const t = useTranslations("thesisEditor.shared")
  const tValidation = useTranslations("validation")
  const saveDiagramSchema = useMemo(() => makeSaveDiagramSchema(tValidation), [tValidation])
  const [svgContent, setSvgContent] = useState<string>("")
  const [loading, setLoading] = useState<boolean>(true)
  const previewRef = useRef<HTMLDivElement>(null)
  const [error, setError] = useState<string | null>(null)
  const [saveDialogOpen, setSaveDialogOpen] = useState(false)

  const { thesis } = useThesisDataContext()
  const { createImage, isCreateLoading } = useImagesApi()

  const form = useForm<SaveDiagramFormData>({
    resolver: zodResolver(saveDiagramSchema),
    defaultValues: {
      alt: "",
    },
    mode: "onBlur",
  })

  const getSvgDimensions = useCallback((svgString: string) => {
    const DEFAULT_WIDTH = 800
    const DEFAULT_HEIGHT = 600
    const VIEWBOX_PARTS = 4

    const parser = new DOMParser()
    const svgDoc = parser.parseFromString(svgString, "image/svg+xml")
    const svgElement = svgDoc.documentElement as Element | null

    // 檢查是否為有效的 SVG 元素
    if (!svgElement) {
      throw new Error("Invalid SVG content: no document element")
    }

    if (svgElement.tagName.toLowerCase() !== "svg") {
      throw new Error("Invalid SVG content: not an SVG element")
    }

    // 推敲原始寬高比例
    let width = parseFloat(svgElement.getAttribute("width") ?? "")
    let height = parseFloat(svgElement.getAttribute("height") ?? "")

    // 如果沒有 width/height，從 viewBox 取
    if ((!width || !height) && svgElement.hasAttribute("viewBox")) {
      const viewBox = svgElement.getAttribute("viewBox")
      if (viewBox) {
        const viewBoxValues = viewBox.split(" ").map(Number)
        if (viewBoxValues.length === VIEWBOX_PARTS) {
          const [, , vbWidth, vbHeight] = viewBoxValues
          width = vbWidth
          height = vbHeight
        }
      }
    }

    // 如果還是沒有寬高，使用默認值
    if (!width || !height) {
      width = DEFAULT_WIDTH
      height = DEFAULT_HEIGHT
    }

    return { svgElement, width, height }
  }, [])

  const svgToFile = useCallback(
    async (svgString: string, filename: string): Promise<File> =>
      await new Promise<File>((resolve, reject) => {
        try {
          const { svgElement, width, height } = getSvgDimensions(svgString)

          // 建立 Canvas，設定為最終輸出尺寸
          const canvas = document.createElement("canvas")
          canvas.width = width
          canvas.height = height

          const ctx = canvas.getContext("2d")
          if (!ctx) {
            throw new Error("Failed to get canvas context")
          }

          // 設定高品質渲染
          ctx.imageSmoothingEnabled = true
          ctx.imageSmoothingQuality = "high"

          // 填滿背景為白色（避免透明背景）
          ctx.fillStyle = "white"
          ctx.fillRect(0, 0, width, height)

          // 創建 SVG 圖像
          const img = new Image()
          img.onload = function () {
            try {
              ctx.drawImage(img, 0, 0)

              // 轉為 PNG Blob
              canvas.toBlob((blob) => {
                if (blob) {
                  const file = new File([blob], filename, { type: "image/png" })
                  resolve(file)
                } else {
                  reject(new Error("Failed to convert SVG to PNG"))
                }
              }, "image/png")
            } catch (error) {
              reject(error)
            }
          }

          img.onerror = function () {
            reject(new Error("Failed to load SVG image"))
          }

          // 將 SVG 轉換為 data URL
          const serializer = new XMLSerializer()
          const svgStringClean = serializer.serializeToString(svgElement)

          // 確保 SVG 有正確的 xmlns
          const svgWithXmlns = svgStringClean.includes("xmlns=")
            ? svgStringClean
            : svgStringClean.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"')

          // 創建 data URL
          const svgDataUrl = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svgWithXmlns)}`
          img.src = svgDataUrl
        } catch (error) {
          reject(error)
        }
      }),
    [getSvgDimensions]
  )

  const handleSubmit = useCallback(
    async (data: SaveDiagramFormData) => {
      if (!thesis?.id || !svgContent) return

      try {
        const file = await svgToFile(svgContent, `${data.alt}.png`)
        const success = await createImage({
          file,
          alt: data.alt,
          thesis_id: thesis.id,
        })

        if (success) {
          form.reset()
          setSaveDialogOpen(false)
        }
      } catch (error) {
        console.error("Failed to save diagram:", error)
        // 可以添加錯誤提示給用戶
      }
    },
    [createImage, form, svgContent, svgToFile, thesis?.id]
  )

  const handleClose = useCallback(() => {
    form.reset()
    setSaveDialogOpen(false)
  }, [form])

  useEffect(() => {
    let isMounted = true
    setLoading(true)
    const initializeMermaid = async () => {
      try {
        await mermaid.parse(source)
        const { svg, bindFunctions } = await mermaid.render(`mermaid-diagram-${id}`, source)
        if (isMounted) {
          setSvgContent(svg)
          setLoading(false)
        }
        // 可選：如需互動功能
        if (previewRef.current) {
          bindFunctions?.(previewRef.current)
        }
      } catch (err: unknown) {
        setError(t("mermaidRenderError", { error: String(err) }))
        setLoading(false)
      }
    }

    initializeMermaid()

    return () => {
      isMounted = false
    }
  }, [id, source, t])

  if (loading) {
    return (
      <Skeleton className="h-[500px] w-full max-w-[500px] overflow-hidden rounded border border-gray-200" />
    )
  }

  if (error) {
    return <div className="text-red-500">{error}</div>
  }

  return (
    <>
      <div className="relative max-h-[400px] max-w-[500px]">
        <Zoom>
          <div
            // eslint-disable-next-line react/no-danger
            dangerouslySetInnerHTML={{ __html: svgContent }}
            ref={previewRef}
            className="flex max-h-[400px] max-w-[500px] items-center justify-center overflow-hidden rounded border border-gray-200 bg-white"
            id={id}
          />
        </Zoom>
        <Button
          className="absolute bottom-2 right-2 z-10"
          size="sm"
          variant="outline"
          onClick={() => setSaveDialogOpen(true)}
        >
          <Save className="h-4 w-4" />
        </Button>
      </div>

      <SaveDiagramDialog
        form={form}
        isCreateLoading={isCreateLoading}
        open={saveDialogOpen}
        onClose={handleClose}
        onOpenChange={setSaveDialogOpen}
        onSubmit={handleSubmit}
      />
    </>
  )
}

export interface SaveDiagramDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  isCreateLoading: boolean
  onSubmit: (data: SaveDiagramFormData) => Promise<void>
  onClose: () => void
  form: ReturnType<typeof useForm<SaveDiagramFormData>>
}

export const SaveDiagramDialog = ({
  open,
  onOpenChange,
  isCreateLoading,
  onSubmit,
  onClose,
  form,
}: SaveDiagramDialogProps) => {
  const t = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{t("saveDiagram")}</DialogTitle>
        </DialogHeader>
        <form className="space-y-4 py-4" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="save-alt">{t("altTextLabel")}</Label>
            <Input
              id="save-alt"
              placeholder={t("diagramAltPlaceholder")}
              {...form.register("alt")}
              className={form.formState.errors.alt ? "border-red-500 focus:border-red-500" : ""}
            />
            {form.formState.errors.alt ? (
              <p className="text-sm text-red-500">{form.formState.errors.alt.message}</p>
            ) : null}
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button disabled={isCreateLoading} type="button" variant="outline" onClick={onClose}>
              {tCommon("cancel")}
            </Button>
            <Button disabled={!form.formState.isValid || isCreateLoading} type="submit">
              {isCreateLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {tCommon("saving")}
                </>
              ) : (
                <>
                  <Save className="mr-2 h-4 w-4" />
                  {t("saveDiagram")}
                </>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
