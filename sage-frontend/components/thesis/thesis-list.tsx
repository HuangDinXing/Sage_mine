"use client"

import { useCallback, useState } from "react"

import { useTranslations } from "next-intl"

import { useRouter } from "next/navigation"

import { useAnalysisApi } from "@/hooks/analysis/use-analysis-api"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { createEmptyThesis } from "@/lib/factories"
import type { Thesis } from "@/types"

import DeleteDialog from "./delete-dialog"
import ThesisCard from "./thesis-card"
import ThesisListSkeleton from "./thesis-list-skeleton"
import ThesisToolbar from "./thesis-toolbar"

const SKELETON_ITEMS_COUNT = 6

export function ThesisList() {
  const t = useTranslations("home")
  const router = useRouter()
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  const [thesisToDelete, setThesisToDelete] = useState<string | null>(null)
  const [triggeringThesisId, setTriggeringThesisId] = useState<string | null>(null)

  const {
    thesisList,
    isListLoading,
    deleteThesis,
    isCreateLoading,
    isDeleteLoading,
    createThesisMutation,
  } = useThesisApi()

  const displayedList = thesisList ?? []

  const { triggerAnalysisMutation } = useAnalysisApi()

  const handleCreateThesis = useCallback(async () => {
    const newThesis = createEmptyThesis()
    const thesisCreate = {
      title: newThesis.title,
      content: newThesis.content,
      abstract: newThesis.abstract,
      acknowledgement: newThesis.acknowledgement,
      authors: newThesis.authors.map(author => ({ name: author.name, email: author.email })),
      keywords: newThesis.keywords.map(keyword => ({ name: keyword.name })),
      references: newThesis.references.map(ref => ({
        entry_type: "article",
        cite_key: ref.cite_key,
      })),
    }

    try {
      // Use raw mutation to obtain created thesis
      const created = await createThesisMutation.mutateAsync(thesisCreate)
      if (created.id) {
        router.push(`/thesis/${created.id}`)
      }
    } catch (e) {
      console.error(e)
    }
  }, [createThesisMutation, router])

  const handleOpenDeleteDialog = useCallback((thesisId: string) => {
    setThesisToDelete(thesisId)
    setDeleteDialogOpen(true)
  }, [])

  const handleConfirmDelete = useCallback(async () => {
    if (!thesisToDelete) return
    await deleteThesis(thesisToDelete)
    setDeleteDialogOpen(false)
    setThesisToDelete(null)
  }, [deleteThesis, thesisToDelete])

  const handleViewAnalysis = useCallback(
    (thesisId: string) => {
      router.push(`/thesis/${thesisId}/analysis`)
    },
    [router]
  )

  const handleTriggerAnalysis = useCallback(
    async (thesisId: string) => {
      setTriggeringThesisId(thesisId)
      try {
        await triggerAnalysisMutation.mutateAsync(thesisId)
      } catch (error) {
        console.error(error)
      } finally {
        setTriggeringThesisId(null)
      }
    },
    [triggerAnalysisMutation]
  )

  if (isListLoading) {
    return (
      <div className="container mx-auto py-12">
        <ThesisListSkeleton count={SKELETON_ITEMS_COUNT} />
      </div>
    )
  }

  return (
    <div className="container mx-auto space-y-8 sm:mx-0">
      {triggeringThesisId ? (
        <div aria-live="polite" className="sr-only">
          {t("analysisStartedSr", { thesisId: triggeringThesisId })}
        </div>
      ) : null}
      <div className="space-y-6">
        <ThesisToolbar isCreateLoading={isCreateLoading} onCreate={handleCreateThesis} />
      </div>

      {thesisList && thesisList.length > 0 ? (
        <>
          {displayedList.length > 0 ? (
            <div className="grid gap-8 sm:grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
              {displayedList.map((thesis: Thesis) => (
                <ThesisCard
                  key={thesis.id}
                  thesis={thesis}
                  triggeringThesisId={triggeringThesisId}
                  onDelete={handleOpenDeleteDialog}
                  onTriggerAnalysis={handleTriggerAnalysis}
                  onViewAnalysis={handleViewAnalysis}
                />
              ))}
            </div>
          ) : (
            <div className="rounded-lg border border-dashed border-muted-foreground/30 py-16 text-center">
              <p className="text-lg text-muted-foreground">{t("noThesesFound")}</p>
            </div>
          )}

          <DeleteDialog
            isDeleting={isDeleteLoading}
            open={deleteDialogOpen}
            onConfirm={handleConfirmDelete}
            onOpenChange={setDeleteDialogOpen}
          />
        </>
      ) : null}
    </div>
  )
}
