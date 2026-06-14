"use client"

import { useCallback, useState } from "react"

import {
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Link as LinkIcon,
  Trash2,
  ZoomIn,
  ZoomOut,
} from "lucide-react"
import { useTranslations } from "next-intl"

import NextImage from "next/image"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { CopyKind } from "@/features/thesis-editor/lib/image-gallery"
import { createApiEndpoint } from "@/lib/api/core"
import type { Image } from "@/types/models"

const MODES_NS = "thesisEditor.modes"
const MIN_ZOOM = 1
const MAX_ZOOM = 4
const ZOOM_STEP = 0.5
const PERCENT = 100

interface ImageLightboxProps {
  images: Image[]
  /** Index into `images`; `null` means the lightbox is closed. */
  index: number | null
  onIndexChange: (index: number | null) => void
  referencedIds: Set<string>
  onCopy: (image: Image, kind: CopyKind) => void
  isCopied: (image: Image, kind: CopyKind) => boolean
  onDelete: (image: Image) => void
}

const formatDate = (image: Image): string => {
  if (image.created_at == null) return ""
  return new Date(image.created_at).toLocaleDateString()
}

export const ImageLightbox = ({
  images,
  index,
  onIndexChange,
  referencedIds,
  onCopy,
  isCopied,
  onDelete,
}: ImageLightboxProps) => {
  const t = useTranslations(MODES_NS)
  const [zoom, setZoom] = useState(MIN_ZOOM)
  const [zoomedIndex, setZoomedIndex] = useState(index)

  const isOpen = index !== null
  const image = index === null ? undefined : images.at(index)

  // Reset zoom during render whenever we switch images or reopen the lightbox,
  // instead of via an effect (which would cause a cascading re-render).
  if (index !== zoomedIndex) {
    setZoomedIndex(index)
    setZoom(MIN_ZOOM)
  }

  const goPrev = useCallback(() => {
    if (index === null || index <= 0) return
    onIndexChange(index - 1)
  }, [index, onIndexChange])

  const goNext = useCallback(() => {
    if (index === null || index >= images.length - 1) return
    onIndexChange(index + 1)
  }, [index, images.length, onIndexChange])

  const hasPrev = index !== null && index > 0
  const hasNext = index !== null && index < images.length - 1

  if (image === undefined) return null

  return (
    <Dialog
      open={isOpen}
      onOpenChange={(open) => {
        if (!open) onIndexChange(null)
      }}
    >
      <DialogContent
        className="flex h-[90vh] w-[95vw] max-w-5xl flex-col gap-0 p-0"
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft") goPrev()
          else if (e.key === "ArrowRight") goNext()
        }}
      >
        <LightboxHeader image={image} isReferenced={referencedIds.has(image.id)} />

        <div className="relative flex-1 overflow-auto bg-muted/10">
          <div
            className="relative mx-auto"
            style={{ width: `${zoom * PERCENT}%`, height: `${zoom * PERCENT}%` }}
          >
            <NextImage
              fill
              alt={image.alt}
              className="object-contain"
              sizes="95vw"
              src={createApiEndpoint(image.url)}
            />
          </div>

          {hasPrev ? (
            <Button
              className="absolute left-3 top-1/2 h-10 w-10 -translate-y-1/2 rounded-full bg-background/80 shadow backdrop-blur"
              size="icon"
              variant="ghost"
              onClick={goPrev}
            >
              <ChevronLeft className="h-5 w-5" />
              <span className="sr-only">{t("previousImage")}</span>
            </Button>
          ) : null}
          {hasNext ? (
            <Button
              className="absolute right-3 top-1/2 h-10 w-10 -translate-y-1/2 rounded-full bg-background/80 shadow backdrop-blur"
              size="icon"
              variant="ghost"
              onClick={goNext}
            >
              <ChevronRight className="h-5 w-5" />
              <span className="sr-only">{t("nextImage")}</span>
            </Button>
          ) : null}
        </div>

        <LightboxFooter
          image={image}
          imagesCount={images.length}
          isCopied={isCopied}
          position={(index ?? 0) + 1}
          zoom={zoom}
          onCopy={onCopy}
          onDelete={onDelete}
          onZoomChange={setZoom}
        />
      </DialogContent>
    </Dialog>
  )
}

const LightboxHeader = ({ image, isReferenced }: { image: Image; isReferenced: boolean }) => {
  const t = useTranslations(MODES_NS)
  const date = formatDate(image)

  return (
    <div className="flex items-start justify-between gap-4 border-b px-6 py-4 pr-12">
      <div className="min-w-0">
        <DialogTitle className="truncate text-base">
          {image.alt !== "" ? image.alt : t("untitledImage")}
        </DialogTitle>
        <DialogDescription asChild>
          <div className="mt-1 flex items-center gap-2 text-xs">
            {date !== "" ? <span>{date}</span> : null}
            <Badge variant={isReferenced ? "secondary" : "outline"}>
              {isReferenced ? t("referenced") : t("unreferenced")}
            </Badge>
          </div>
        </DialogDescription>
      </div>
    </div>
  )
}

interface LightboxFooterProps {
  image: Image
  position: number
  imagesCount: number
  zoom: number
  onZoomChange: React.Dispatch<React.SetStateAction<number>>
  isCopied: (image: Image, kind: CopyKind) => boolean
  onCopy: (image: Image, kind: CopyKind) => void
  onDelete: (image: Image) => void
}

const LightboxFooter = ({
  image,
  position,
  imagesCount,
  zoom,
  onZoomChange,
  isCopied,
  onCopy,
  onDelete,
}: LightboxFooterProps) => {
  const t = useTranslations(MODES_NS)

  return (
    <div className="flex items-center justify-between gap-4 border-t px-6 py-3">
      <div className="flex items-center gap-1">
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="h-8 w-8"
              disabled={zoom <= MIN_ZOOM}
              size="icon"
              variant="ghost"
              onClick={() => onZoomChange((z) => Math.max(MIN_ZOOM, z - ZOOM_STEP))}
            >
              <ZoomOut className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>{t("zoomOut")}</TooltipContent>
        </Tooltip>
        <button
          className="min-w-[3rem] text-center text-xs text-muted-foreground hover:text-foreground"
          title={t("resetZoom")}
          type="button"
          onClick={() => onZoomChange(MIN_ZOOM)}
        >
          {Math.round(zoom * PERCENT)}%
        </button>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="h-8 w-8"
              disabled={zoom >= MAX_ZOOM}
              size="icon"
              variant="ghost"
              onClick={() => onZoomChange((z) => Math.min(MAX_ZOOM, z + ZOOM_STEP))}
            >
              <ZoomIn className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>{t("zoomIn")}</TooltipContent>
        </Tooltip>
        <span className="ml-2 text-xs text-muted-foreground">
          {position} / {imagesCount}
        </span>
      </div>

      <div className="flex items-center gap-2">
        <Button size="sm" variant="outline" onClick={() => onCopy(image, "md")}>
          {isCopied(image, "md") ? (
            <Check className="mr-1 h-4 w-4" />
          ) : (
            <Copy className="mr-1 h-4 w-4" />
          )}
          {t("copyMarkdown")}
        </Button>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="h-8 w-8"
              size="icon"
              variant="ghost"
              onClick={() => onCopy(image, "link")}
            >
              {isCopied(image, "link") ? (
                <Check className="h-4 w-4" />
              ) : (
                <LinkIcon className="h-4 w-4" />
              )}
            </Button>
          </TooltipTrigger>
          <TooltipContent>{t("copyLink")}</TooltipContent>
        </Tooltip>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="h-8 w-8 text-destructive hover:text-destructive"
              size="icon"
              variant="ghost"
              onClick={() => onDelete(image)}
            >
              <Trash2 className="h-4 w-4" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>{t("deleteImage")}</TooltipContent>
        </Tooltip>
      </div>
    </div>
  )
}
