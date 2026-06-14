"use client"

import { useCallback, useMemo, useRef, useState } from "react"

import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useImagesApi } from "@/features/thesis-editor/hooks/images/use-images-api"
import { buildImageMarkdown, sortImages } from "@/features/thesis-editor/lib/image-gallery"
import type { CopiedState, CopyKind, SortKey } from "@/features/thesis-editor/lib/image-gallery"
import type { Image } from "@/features/thesis-editor/types/image"

const COPY_TIMEOUT = 2000

export const useImageGallery = () => {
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
      if (image.url !== "" && content.includes(image.url)) ids.add(image.id)
    }
    return ids
  }, [thesis?.content, managedImages])

  const visibleImages = useMemo(() => {
    const query = search.trim().toLowerCase()
    const filtered =
      query !== ""
        ? managedImages.filter((image) => image.alt.toLowerCase().includes(query))
        : managedImages
    return sortImages(filtered, sort)
  }, [managedImages, search, sort])

  const handleCopy = useCallback((image: Image, kind: CopyKind) => {
    const text = kind === "md" ? buildImageMarkdown(image) : image.url
    navigator.clipboard.writeText(text).catch(() => undefined)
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
    (imageId: string) => {
      const next = editedImageName.trim()
      if (next === "") return
      const run = async (): Promise<void> => {
        const success = await updateImage(imageId, { alt: editedImageName })
        if (success) setEditingImageId(null)
      }
      run().catch(() => undefined)
    },
    [editedImageName, updateImage]
  )

  const cancelImageNameEdit = useCallback(() => setEditingImageId(null), [])

  const confirmDelete = useCallback(() => {
    if (deleteTarget === null) return
    const run = async (): Promise<void> => {
      const success = await deleteImage(deleteTarget.id)
      if (success) {
        setLightboxIndex(null)
        setDeleteTarget(null)
      }
    }
    run().catch(() => undefined)
  }, [deleteTarget, deleteImage])

  return {
    managedImages,
    visibleImages,
    referencedIds,
    isListLoading,
    isCopied,
    handleCopy,
    editingImageId,
    editedImageName,
    setEditedImageName,
    editInputRef,
    startImageNameEdit,
    saveImageNameEdit,
    cancelImageNameEdit,
    search,
    setSearch,
    sort,
    setSort,
    lightboxIndex,
    setLightboxIndex,
    deleteTarget,
    setDeleteTarget,
    confirmDelete,
  }
}
