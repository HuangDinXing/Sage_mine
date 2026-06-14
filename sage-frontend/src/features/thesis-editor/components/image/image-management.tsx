"use client"

import { useCallback, useMemo, useRef, useState } from "react"

import {
  Check,
  Copy,
  Edit,
  ImageIcon,
  Link as LinkIcon,
  Loader2,
  Maximize2,
  MoreVertical,
  Save,
  Search,
  Trash2,
} from "lucide-react"
import { useTranslations } from "next-intl"

import NextImage from "next/image"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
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
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { ImageLightbox } from "@/features/thesis-editor/components/image/image-lightbox"
import { UploadImageDialog } from "@/features/thesis-editor/components/image/upload-image-dialog"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"
import { generateSlug } from "@/features/thesis-editor/lib/slug"
import { createApiEndpoint } from "@/lib/api/core"
import type { Image } from "@/types/models"

const COPY_TIMEOUT = 2000

type CopyKind = "md" | "link"
type SortKey = "newest" | "oldest" | "name"

interface CopiedState {
  id: string
  kind: CopyKind
}

const formatImageDate = (image: Image): string => {
  if (!image.created_at) return new Date().toLocaleDateString()
  return new Date(image.created_at).toLocaleDateString()
}

const buildMarkdown = (image: Image): string => {
  const slug = generateSlug(image.alt || "image")
  return `![${image.alt}](${image.url}){#fig:${slug}}`
}

const sortImages = (images: Image[], sort: SortKey): Image[] => {
  const time = (image: Image) => (image.created_at ? new Date(image.created_at).getTime() : 0)
  return [...images].sort((a, b) => {
    if (sort === "name") return (a.alt || "").localeCompare(b.alt || "")
    return sort === "newest" ? time(b) - time(a) : time(a) - time(b)
  })
}

export const ImageManagement = () => {
  const t = useTranslations("thesisEditor.modes")
  const tCommon = useTranslations("common")
  const { images, updateImage, deleteImage, isListLoading } = useImagesApi()
  const { thesis } = useThesisDataContext()

  const [copied, setCopied] = useState<CopiedState | null>(null)
  const [editingImageId, setEditingImageId] = useState<string | null>(null)
  const [editedImageName, setEditedImageName] = useState("")
  const [search, setSearch] = useState("")
  const [sort, setSort] = useState<SortKey>("newest")
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Image | null>(null)
  const editInputRef = useRef<HTMLInputElement>(null)

  const managedImages: Image[] = useMemo(() => images ?? [], [images])

  // An image counts as referenced when its URL appears anywhere in the thesis
  // markdown — the same URL we emit when copying its Markdown snippet.
  const referencedIds = useMemo(() => {
    const content = thesis?.content ?? ""
    const ids = new Set<string>()
    for (const image of managedImages) {
      if (image.url && content.includes(image.url)) ids.add(image.id)
    }
    return ids
  }, [thesis?.content, managedImages])

  const visibleImages = useMemo(() => {
    const query = search.trim().toLowerCase()
    const filtered = query
      ? managedImages.filter((image) => (image.alt || "").toLowerCase().includes(query))
      : managedImages
    return sortImages(filtered, sort)
  }, [managedImages, search, sort])

  const handleCopy = useCallback((image: Image, kind: CopyKind) => {
    const text = kind === "md" ? buildMarkdown(image) : image.url
    navigator.clipboard.writeText(text)
    setCopied({ id: image.id, kind })
    setTimeout(() => setCopied(null), COPY_TIMEOUT)
  }, [])

  const isCopied = useCallback(
    (image: Image, kind: CopyKind) => copied?.id === image.id && copied.kind === kind,
    [copied]
  )

  const startImageNameEdit = useCallback((image: Image) => {
    setEditingImageId(image.id)
    setEditedImageName(image.alt)
    setTimeout(() => editInputRef.current?.focus(), 0)
  }, [])

  const saveImageNameEdit = useCallback(
    async (imageId: string) => {
      if (!editedImageName.trim()) return
      const success = await updateImage(imageId, { alt: editedImageName })
      if (success) setEditingImageId(null)
    },
    [editedImageName, updateImage]
  )

  const confirmDelete = useCallback(async () => {
    if (!deleteTarget) return
    const success = await deleteImage(deleteTarget.id)
    if (success) {
      setLightboxIndex(null)
      setDeleteTarget(null)
    }
  }, [deleteTarget, deleteImage])

  const renderImageCard = (image: Image, index: number) => {
    const isEditing = editingImageId === image.id
    const isReferenced = referencedIds.has(image.id)

    return (
      <Card key={image.id} className="group overflow-hidden">
        <div className="relative aspect-[4/3] overflow-hidden bg-muted/30">
          <button
            aria-label={t("viewLarger")}
            className="flex h-full w-full items-center justify-center p-3"
            type="button"
            onClick={() => setLightboxIndex(index)}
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
              <DropdownMenuItem onClick={() => setLightboxIndex(index)}>
                <Maximize2 className="h-4 w-4" />
                {t("viewLarger")}
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => handleCopy(image, "link")}>
                <LinkIcon className="h-4 w-4" />
                {t("copyLink")}
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => startImageNameEdit(image)}>
                <Edit className="h-4 w-4" />
                {t("editName")}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                className="text-destructive focus:text-destructive"
                onClick={() => setDeleteTarget(image)}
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
                value={editedImageName}
                onChange={(e) => setEditedImageName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    saveImageNameEdit(image.id).catch(() => {})
                  } else if (e.key === "Escape") {
                    setEditingImageId(null)
                  }
                }}
              />
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    className="h-8 w-8 shrink-0"
                    size="icon"
                    variant="ghost"
                    onClick={async () => await saveImageNameEdit(image.id)}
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
              {image.alt || t("untitledImage")}
            </div>
          )}
          <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
            <ImageIcon className="h-3 w-3" />
            <span>{t("imageLabel")}</span>
            <span className="mx-1">•</span>
            <span>{formatImageDate(image)}</span>
          </div>
        </CardContent>

        <CardFooter className="px-4 pb-4 pt-2">
          <Button
            className="w-full"
            size="sm"
            variant="secondary"
            onClick={() => handleCopy(image, "md")}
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

  const renderEmptyState = () => (
    <Empty className="col-span-full border py-20">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <ImageIcon />
        </EmptyMedia>
        <EmptyTitle>{t("noImagesTitle")}</EmptyTitle>
        <EmptyDescription>{t("noImagesHint")}</EmptyDescription>
      </EmptyHeader>
    </Empty>
  )

  const renderNoResultsState = () => (
    <Empty className="col-span-full border py-20">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <Search />
        </EmptyMedia>
        <EmptyTitle>{t("noSearchResultsTitle")}</EmptyTitle>
        <EmptyDescription>{t("noSearchResultsHint")}</EmptyDescription>
      </EmptyHeader>
    </Empty>
  )

  const renderLoadingState = () => (
    <div className="col-span-full">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, index) => (
          <Card key={index} className="overflow-hidden">
            <div className="flex h-[180px] items-center justify-center bg-muted/20 p-2">
              <Skeleton className="h-full w-full" />
            </div>
            <CardContent className="p-3">
              <div className="flex items-center justify-between">
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-6 w-6" />
              </div>
              <div className="mt-2 flex items-center gap-1">
                <Skeleton className="h-3 w-3" />
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-3 w-1" />
                <Skeleton className="h-3 w-20" />
              </div>
            </CardContent>
            <CardFooter className="flex justify-center p-3 pt-0">
              <Skeleton className="h-8 w-32" />
            </CardFooter>
          </Card>
        ))}
      </div>
    </div>
  )

  const renderLoadingOverlay = () => (
    <div className="flex items-center justify-center">
      <Loader2 className="h-4 w-4 animate-spin" />
      <span className="ml-2 text-sm text-muted-foreground">{t("loadingImages")}</span>
    </div>
  )

  const renderToolbar = () => (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
      <div className="text-sm text-muted-foreground">
        {isListLoading ? renderLoadingOverlay() : t("imageCount", { count: managedImages.length })}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="h-9 w-[200px] pl-8"
            placeholder={t("searchImagesPlaceholder")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <Select
          value={sort}
          onValueChange={(value) => {
            if (value === "newest" || value === "oldest" || value === "name") setSort(value)
          }}
        >
          <SelectTrigger className="h-9 w-[150px]">
            <SelectValue placeholder={t("sortLabel")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="newest">{t("sortNewest")}</SelectItem>
            <SelectItem value="oldest">{t("sortOldest")}</SelectItem>
            <SelectItem value="name">{t("sortNameAsc")}</SelectItem>
          </SelectContent>
        </Select>
        <UploadImageDialog />
        {/* TODO: Implement image generation dialog */}
        {/* <GenerateImageDialog /> */}
      </div>
    </div>
  )

  const renderGrid = () => {
    if (isListLoading) return renderLoadingState()
    if (managedImages.length === 0) return renderEmptyState()
    if (visibleImages.length === 0) return renderNoResultsState()
    return visibleImages.map(renderImageCard)
  }

  return (
    <div>
      {renderToolbar()}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">{renderGrid()}</div>

      <ImageLightbox
        images={visibleImages}
        index={lightboxIndex}
        isCopied={isCopied}
        referencedIds={referencedIds}
        onCopy={handleCopy}
        onDelete={setDeleteTarget}
        onIndexChange={setLightboxIndex}
      />

      <AlertDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
      >
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t("deleteImageConfirmTitle")}</AlertDialogTitle>
            <AlertDialogDescription>{t("deleteImageConfirmDescription")}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>{tCommon("cancel")}</AlertDialogCancel>
            <AlertDialogAction
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
              onClick={confirmDelete}
            >
              {tCommon("delete")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
