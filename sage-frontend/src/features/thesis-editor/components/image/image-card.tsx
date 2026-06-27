"use client"

import { memo } from "react"

import {
  Check,
  Copy,
  Edit,
  ImageIcon,
  Link as LinkIcon,
  Maximize2,
  MoreVertical,
  Save,
  Trash2,
} from "lucide-react"
import { useTranslations } from "next-intl"

import NextImage from "next/image"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter } from "@/components/ui/card"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Input } from "@/components/ui/input"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { formatImageDate } from "@/features/thesis-editor/lib/image-gallery"
import type { CopyKind } from "@/features/thesis-editor/lib/image-gallery"
import type { Image } from "@/features/thesis-editor/types/image"
import { createApiEndpoint } from "@/lib/api/core"

interface ImageCardProps {
  image: Image
  index: number
  isEditing: boolean
  isReferenced: boolean
  editedName: string
  editInputRef: React.RefObject<HTMLInputElement | null>
  isCopied: (image: Image, kind: CopyKind) => boolean
  onView: (index: number) => void
  onCopy: (image: Image, kind: CopyKind) => void
  onStartEdit: (image: Image) => void
  onEditedNameChange: (value: string) => void
  onSaveEdit: (imageId: string) => void
  onCancelEdit: () => void
  onDelete: (image: Image) => void
}

const ImageCardBase = ({
  image,
  index,
  isEditing,
  isReferenced,
  editedName,
  editInputRef,
  isCopied,
  onView,
  onCopy,
  onStartEdit,
  onEditedNameChange,
  onSaveEdit,
  onCancelEdit,
  onDelete,
}: ImageCardProps) => {
  const t = useTranslations("thesisEditor.panes")
  const tCommon = useTranslations("common")

  return (
    <Card className="group overflow-hidden">
      <div className="relative aspect-[4/3] overflow-hidden bg-muted/30">
        <button
          aria-label={t("viewLarger")}
          className="flex h-full w-full items-center justify-center p-3"
          type="button"
          onClick={() => onView(index)}
        >
          <NextImage
            alt={image.alt}
            className="max-h-full max-w-full object-contain"
            height={240}
            src={createApiEndpoint(image.url)}
            width={320}
          />
        </button>

        <Badge
          className="pointer-events-none absolute left-2 top-2 shadow-sm"
          variant={isReferenced ? "secondary" : "outline"}
        >
          {isReferenced ? t("referenced") : t("unreferenced")}
        </Badge>

        {/* Hover affordance: dim the thumbnail and surface a "view larger" cue. */}
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-black/0 opacity-0 transition group-hover:bg-black/30 group-hover:opacity-100">
          <div className="rounded-full bg-background/90 p-2.5 shadow-md">
            <Maximize2 className="h-5 w-5" />
          </div>
        </div>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button
              aria-label={tCommon("more")}
              className="absolute right-2 top-2 h-8 w-8 bg-background/80 opacity-0 shadow-sm backdrop-blur transition focus-visible:opacity-100 group-hover:opacity-100 data-[state=open]:opacity-100"
              size="icon"
              variant="ghost"
            >
              <MoreVertical className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onClick={() => onView(index)}>
              <Maximize2 className="h-4 w-4" />
              {t("viewLarger")}
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => onCopy(image, "link")}>
              <LinkIcon className="h-4 w-4" />
              {t("copyLink")}
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => onStartEdit(image)}>
              <Edit className="h-4 w-4" />
              {t("editName")}
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className="text-destructive focus:text-destructive"
              onClick={() => onDelete(image)}
            >
              <Trash2 className="h-4 w-4" />
              {t("deleteImage")}
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <CardContent className="px-4 pb-2 pt-3">
        {isEditing ? (
          <div className="flex items-center gap-2">
            <Input
              ref={editInputRef}
              className="h-8 text-sm"
              value={editedName}
              onChange={(e) => onEditedNameChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") onSaveEdit(image.id)
                else if (e.key === "Escape") onCancelEdit()
              }}
            />
            <Tooltip>
              <TooltipTrigger asChild>
                <Button
                  className="h-8 w-8 shrink-0"
                  size="icon"
                  variant="ghost"
                  onClick={() => onSaveEdit(image.id)}
                >
                  <Save className="h-4 w-4" />
                </Button>
              </TooltipTrigger>
              <TooltipContent>
                <p>{tCommon("save")}</p>
              </TooltipContent>
            </Tooltip>
          </div>
        ) : (
          <div className="truncate text-sm font-medium" title={image.alt}>
            {image.alt !== "" ? image.alt : t("untitledImage")}
          </div>
        )}
        <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
          <ImageIcon className="h-3 w-3" />
          <span>{t("imageLabel")}</span>
          {formatImageDate(image) !== "" ? (
            <>
              <span className="mx-1">•</span>
              <span>{formatImageDate(image)}</span>
            </>
          ) : null}
        </div>
      </CardContent>

      <CardFooter className="px-4 pb-4 pt-2">
        <Button
          className="w-full"
          size="sm"
          variant="secondary"
          onClick={() => onCopy(image, "md")}
        >
          {isCopied(image, "md") ? (
            <Check className="mr-1.5 h-4 w-4" />
          ) : (
            <Copy className="mr-1.5 h-4 w-4" />
          )}
          {t("copyMarkdown")}
        </Button>
      </CardFooter>
    </Card>
  )
}

// Memoized so typing in the gallery search box doesn't re-render every
// unchanged thumbnail (props stay referentially stable across that render).
export const ImageCard = memo(ImageCardBase)
