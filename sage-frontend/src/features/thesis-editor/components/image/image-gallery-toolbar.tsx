"use client"

import { Loader2, Search } from "lucide-react"
import { useTranslations } from "next-intl"

import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { UploadImageDialog } from "@/features/thesis-editor/components/image/upload-image-dialog"
import type { SortKey } from "@/features/thesis-editor/lib/image-gallery"

interface ImageGalleryToolbarProps {
  count: number
  isLoading: boolean
  search: string
  onSearchChange: (value: string) => void
  sort: SortKey
  onSortChange: (sort: SortKey) => void
}

export const ImageGalleryToolbar = ({
  count,
  isLoading,
  search,
  onSearchChange,
  sort,
  onSortChange,
}: ImageGalleryToolbarProps) => {
  const t = useTranslations("thesisEditor.panes")

  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
      <div className="text-sm text-muted-foreground">
        {isLoading ? (
          <div className="flex items-center justify-center">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span className="ml-2 text-sm text-muted-foreground">{t("loadingImages")}</span>
          </div>
        ) : (
          t("imageCount", { count })
        )}
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search className="absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            className="h-9 w-[200px] pl-8"
            placeholder={t("searchImagesPlaceholder")}
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
          />
        </div>
        <Select
          value={sort}
          onValueChange={(value) => {
            if (value === "newest" || value === "oldest" || value === "name") onSortChange(value)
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
      </div>
    </div>
  )
}
