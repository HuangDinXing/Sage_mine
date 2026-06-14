"use client"

import { useCallback, useState } from "react"

import { useRouter } from "next/navigation"

import { useAnalysisApi } from "@/hooks/analysis/use-analysis-api"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { createEmptyThesis } from "@/lib/factories"

export function useThesisListActions() {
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

  const { triggerAnalysisMutation } = useAnalysisApi()

  const handleCreateThesis = useCallback(async () => {
    const newThesis = createEmptyThesis()
    const thesisCreate = {
      title: newThesis.title,
      content: newThesis.content,
      abstract: newThesis.abstract,
      acknowledgement: newThesis.acknowledgement,
      authors: newThesis.authors.map((author) => ({ name: author.name, email: author.email })),
      keywords: newThesis.keywords.map((keyword) => ({ name: keyword.name })),
      references: newThesis.references.map((ref) => ({
        entry_type: "article",
        cite_key: ref.cite_key,
      })),
    }

    try {
      // Use raw mutation to obtain created thesis
      const created = await createThesisMutation.mutateAsync(thesisCreate)
      if (created.id !== "") {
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
    if (thesisToDelete === null) return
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

  return {
    thesisList,
    isListLoading,
    isCreateLoading,
    isDeleteLoading,
    deleteDialogOpen,
    setDeleteDialogOpen,
    triggeringThesisId,
    handleCreateThesis,
    handleOpenDeleteDialog,
    handleConfirmDelete,
    handleViewAnalysis,
    handleTriggerAnalysis,
  }
}
