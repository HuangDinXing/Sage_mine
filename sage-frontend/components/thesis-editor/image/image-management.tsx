"use client"

import { useCallback, useRef, useState } from "react"

import { AnimatePresence, motion } from "framer-motion"
import { Check, Copy, Edit, ImageIcon, Loader2, Save } from "lucide-react"

import NextImage from "next/image"

import { UploadImageDialog } from "@/components/thesis-editor/image/upload-image-dialog"
import { generateSlug } from "@/lib/slug"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { useImagesApi } from "@/hooks/images/use-images-api"
import { createApiEndpoint } from "@/lib/api/core"
import type { Image } from "@/types/models"

const COPY_TIMEOUT = 2000

const formatImageDate = (image: Image): string => {
  if (!image.created_at) return new Date().toLocaleDateString()
  return new Date(image.created_at).toLocaleDateString()
}

export const ImageManagement = () => {
  const { images, updateImage, isListLoading } = useImagesApi()
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [editingImageId, setEditingImageId] = useState<string | null>(null)
  const [editedImageName, setEditedImageName] = useState("")
  const editInputRef = useRef<HTMLInputElement>(null)

  const managedImages: Image[] = images ?? []

  const copyImageMarkdown = (image: Image) => {
    const slug = generateSlug(image.alt || "image")
    const markdownText = `![${image.alt}](${image.url}){#fig:${slug}}`
    navigator.clipboard.writeText(markdownText)
    setCopiedId(image.id)
    setTimeout(() => setCopiedId(null), COPY_TIMEOUT)
  }

  const startImageNameEdit = useCallback((image: Image) => {
    setEditingImageId(image.id)
    setEditedImageName(image.alt)
    setTimeout(() => editInputRef.current?.focus(), 0)
  }, [])

  const saveImageNameEdit = useCallback(
    async (imageId: string) => {
      if (!editedImageName.trim()) return

      const success = await updateImage(imageId, { alt: editedImageName })

      if (success) {
        setEditingImageId(null)
      }
    },
    [editedImageName, updateImage]
  )

  const renderImageCard = (image: Image) => {
    const isEditing = editingImageId === image.id

    return (
      <motion.div
        key={image.id}
        animate={{ opacity: 1, scale: 1 }}
        initial={{ opacity: 0, scale: 0.9 }}
        transition={{ duration: 0.3 }}
      >
        <Card className="overflow-hidden">
          <div className="flex h-[150px] items-center justify-center bg-muted/20 p-2">
            <NextImage
              alt={image.alt}
              className="max-h-full max-w-full object-contain"
              height={150}
              src={createApiEndpoint(image.url)}
              width={250}
              onError={() => {
                // Handle error if needed
              }}
            />
          </div>
          <CardContent className="p-3">
            {isEditing ? (
              <div className="flex items-center gap-2">
                <Input
                  ref={editInputRef}
                  className="text-sm"
                  value={editedImageName}
                  onChange={e => setEditedImageName(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === "Enter") {
                      saveImageNameEdit(image.id).catch(() => {})
                    } else if (e.key === "Escape") {
                      setEditingImageId(null)
                    }
                  }}
                />
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        className="h-8 w-8"
                        size="icon"
                        variant="ghost"
                        onClick={async () => await saveImageNameEdit(image.id)}
                      >
                        <Save className="h-4 w-4" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Save</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            ) : (
              <div className="flex items-center justify-between">
                <div className="truncate text-sm font-medium" title={image.alt}>
                  {image.alt || "Untitled image"}
                </div>
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        className="ml-2 h-6 w-6"
                        size="icon"
                        variant="ghost"
                        onClick={() => startImageNameEdit(image)}
                      >
                        <Edit className="h-3 w-3" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Edit name</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            )}
            <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
              <ImageIcon className="h-3 w-3" />
              <span>Image</span>
              <span className="mx-1">•</span>
              <span>{formatImageDate(image)}</span>
            </div>
          </CardContent>
          <CardFooter className="flex justify-center p-3 pt-0">
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    className="h-8 px-2"
                    size="sm"
                    variant="outline"
                    onClick={() => copyImageMarkdown(image)}
                  >
                    {copiedId === image.id ? (
                      <Check className="mr-1 h-4 w-4" />
                    ) : (
                      <Copy className="mr-1 h-4 w-4" />
                    )}
                    Copy Markdown
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>Copy markdown</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
          </CardFooter>
        </Card>
      </motion.div>
    )
  }

  const renderEmptyState = () => {
    if (isListLoading) {
      return renderLoadingState()
    }

    return (
      <motion.div
        animate={{ opacity: 1 }}
        className="col-span-full flex h-[300px] flex-col items-center justify-center text-muted-foreground"
        initial={{ opacity: 0 }}
      >
        <ImageIcon className="mb-4 h-16 w-16" />
        <p>No images in your collection yet</p>
        <p className="mt-2 text-sm">Add images using the buttons above</p>
      </motion.div>
    )
  }

  const renderLoadingState = () => (
    <div className="col-span-full">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, index) => (
          <Card key={index} className="overflow-hidden">
            <div className="flex h-[150px] items-center justify-center bg-muted/20 p-2">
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
      <span className="ml-2 text-sm text-muted-foreground">Loading images...</span>
    </div>
  )

  const renderActionButtons = () => (
    <div className="flex gap-2">
      <UploadImageDialog />
      {/* TODO: Implement image generation dialog */}
      {/* <GenerateImageDialog /> */}
    </div>
  )

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-4xl">
        <h2 className="mb-4 text-xl font-bold">Image Management</h2>
        <p className="mb-4 text-sm text-muted-foreground">
          Manage all images used in your document. You can add new images and copy their markdown
          syntax.
        </p>

        <div className="mb-4 flex items-center justify-between">
          <div className="text-sm text-muted-foreground">
            {isListLoading ? (
              renderLoadingOverlay()
            ) : (
              <>
                {managedImages.length} image{managedImages.length !== 1 ? "s" : ""} in your
                collection
              </>
            )}
          </div>
          {renderActionButtons()}
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence>
            {isListLoading
              ? renderLoadingState()
              : managedImages.length === 0
                ? renderEmptyState()
                : managedImages.map(renderImageCard)}
          </AnimatePresence>
        </div>
      </div>
    </div>
  )
}
