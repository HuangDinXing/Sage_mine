"use client"

import { ImageIcon, Search } from "lucide-react"
import { useTranslations } from "next-intl"

import { Card, CardContent, CardFooter } from "@/components/ui/card"
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/ui/empty"
import { Skeleton } from "@/components/ui/skeleton"

// Stable keys for skeleton placeholders — position is identity here, but a
// fixed list keeps React's reconciler off array indices.
const SKELETON_KEYS = ["a", "b", "c", "d", "e", "f"] as const

export const ImageGalleryEmptyState = () => {
  const t = useTranslations("thesisEditor.panes")
  return (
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
}

export const ImageGalleryNoResultsState = () => {
  const t = useTranslations("thesisEditor.panes")
  return (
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
}

export const ImageGalleryLoadingState = () => (
  <div className="col-span-full">
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      {SKELETON_KEYS.map((key) => (
        <Card key={key} className="overflow-hidden">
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
