"use client"

import { useTranslations } from "next-intl"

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
import { ImageCard } from "@/features/thesis-editor/components/image/image-card"
import {
  ImageGalleryEmptyState,
  ImageGalleryLoadingState,
  ImageGalleryNoResultsState,
} from "@/features/thesis-editor/components/image/image-gallery-states"
import { ImageGalleryToolbar } from "@/features/thesis-editor/components/image/image-gallery-toolbar"
import { ImageLightbox } from "@/features/thesis-editor/components/image/image-lightbox"
import { useImageGallery } from "@/features/thesis-editor/hooks/images/use-image-gallery"

export const ImageManagement = () => {
  const t = useTranslations("thesisEditor.modes")
  const tCommon = useTranslations("common")
  const gallery = useImageGallery()

  const renderGrid = () => {
    if (gallery.isListLoading) return <ImageGalleryLoadingState />
    if (gallery.managedImages.length === 0) return <ImageGalleryEmptyState />
    if (gallery.visibleImages.length === 0) return <ImageGalleryNoResultsState />
    return gallery.visibleImages.map((image, index) => (
      <ImageCard
        key={image.id}
        editInputRef={gallery.editInputRef}
        editedName={gallery.editedImageName}
        image={image}
        index={index}
        isCopied={gallery.isCopied}
        isEditing={gallery.editingImageId === image.id}
        isReferenced={gallery.referencedIds.has(image.id)}
        onCancelEdit={gallery.cancelImageNameEdit}
        onCopy={gallery.handleCopy}
        onDelete={gallery.setDeleteTarget}
        onEditedNameChange={gallery.setEditedImageName}
        onSaveEdit={gallery.saveImageNameEdit}
        onStartEdit={gallery.startImageNameEdit}
        onView={gallery.setLightboxIndex}
      />
    ))
  }

  return (
    <div>
      <ImageGalleryToolbar
        count={gallery.managedImages.length}
        isLoading={gallery.isListLoading}
        search={gallery.search}
        sort={gallery.sort}
        onSearchChange={gallery.setSearch}
        onSortChange={gallery.setSort}
      />

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">{renderGrid()}</div>

      <ImageLightbox
        images={gallery.visibleImages}
        index={gallery.lightboxIndex}
        isCopied={gallery.isCopied}
        referencedIds={gallery.referencedIds}
        onCopy={gallery.handleCopy}
        onDelete={gallery.setDeleteTarget}
        onIndexChange={gallery.setLightboxIndex}
      />

      <AlertDialog
        open={gallery.deleteTarget !== null}
        onOpenChange={(open) => {
          if (!open) gallery.setDeleteTarget(null)
        }}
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
              onClick={gallery.confirmDelete}
            >
              {tCommon("delete")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
