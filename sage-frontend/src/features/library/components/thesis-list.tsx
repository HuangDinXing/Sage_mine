"use client"

import { SearchX } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { useThesisActions } from "@/features/library/hooks/use-thesis-actions"
import { useThesisFilters } from "@/features/library/hooks/use-thesis-filters"
import { filterAndSortTheses } from "@/features/library/lib/thesis-filters"
import type { Thesis } from "@/types"

import { DeleteThesisDialog } from "./delete-thesis-dialog"
import { ThesisCard } from "./thesis-card"
import { ThesisEmptyState } from "./thesis-empty-state"
import { ThesisListSkeleton } from "./thesis-list-skeleton"
import { ThesisToolbar } from "./thesis-toolbar"

const SKELETON_ITEMS_COUNT = 6

export function ThesisList() {
  const t = useTranslations("home")
  const {
    thesisList,
    isListLoading,
    isCreateLoading,
    isDeleteLoading,
    deleteDialogOpen,
    setDeleteDialogOpen,
    triggeringThesisId,
    handleCreate,
    openDeleteDialog,
    confirmDelete,
    handleViewAnalysis,
    handleTriggerAnalysis,
  } = useThesisActions()
  const { filters, hasActiveFilters, clearFilters } = useThesisFilters()

  if (isListLoading) {
    return <ThesisListSkeleton count={SKELETON_ITEMS_COUNT} />
  }

  const allTheses = thesisList ?? []
  const displayedList = filterAndSortTheses(allTheses, {
    query: filters.q,
    status: filters.status,
    sort: filters.sort,
  })

  return (
    <div className="space-y-6 @container">
      {triggeringThesisId !== null ? (
        <div aria-live="polite" className="sr-only">
          {t("analysisStartedSr", { thesisId: triggeringThesisId })}
        </div>
      ) : null}

      {allTheses.length > 0 ? (
        <>
          <ThesisToolbar isCreateLoading={isCreateLoading} onCreate={handleCreate} />

          {displayedList.length > 0 ? (
            <div className="grid gap-4 @2xl:grid-cols-2 @2xl:gap-6 @5xl:grid-cols-3">
              {displayedList.map((thesis: Thesis) => (
                <ThesisCard
                  key={thesis.id}
                  isTriggering={triggeringThesisId === thesis.id}
                  thesis={thesis}
                  onDelete={openDeleteDialog}
                  onTriggerAnalysis={handleTriggerAnalysis}
                  onViewAnalysis={handleViewAnalysis}
                />
              ))}
            </div>
          ) : (
            <Empty className="border py-12">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <SearchX />
                </EmptyMedia>
                <EmptyTitle>{t("noMatchTitle")}</EmptyTitle>
                <EmptyDescription>{t("noMatchDescription")}</EmptyDescription>
              </EmptyHeader>
              {hasActiveFilters ? (
                <EmptyContent>
                  <Button variant="outline" onClick={clearFilters}>
                    {t("clearFilters")}
                  </Button>
                </EmptyContent>
              ) : null}
            </Empty>
          )}
        </>
      ) : (
        <ThesisEmptyState isCreateLoading={isCreateLoading} onCreate={handleCreate} />
      )}

      <DeleteThesisDialog
        isDeleting={isDeleteLoading}
        open={deleteDialogOpen}
        onConfirm={confirmDelete}
        onOpenChange={setDeleteDialogOpen}
      />
    </div>
  )
}
