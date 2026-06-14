"use client"

import { useCallback, useState } from "react"

import { useRouter } from "next/navigation"

import { createEmptyThesis } from "@/features/library/lib/factories"
import { useAnalysisApi } from "@/features/review"

import { useThesisCollection } from "./use-thesis-collection"

// UI orchestration for the home thesis list: composes the collection data hook
// (create / delete) with review's analysis trigger and owns the local
// interaction state (delete dialog + which card is currently analyzing).
export function useThesisActions() {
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
  } = useThesisCollection()

  const { triggerAnalysisMutation } = useAnalysisApi()

  const handleCreate = useCallback(async () => {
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
      // Use the raw mutation to obtain the created thesis and navigate into it.
      const created = await createThesisMutation.mutateAsync(thesisCreate)
      if (created.id !== "") {
        router.push(`/thesis/${created.id}`)
      }
    } catch (e) {
      console.error(e)
    }
  }, [createThesisMutation, router])

  const openDeleteDialog = useCallback((thesisId: string) => {
    setThesisToDelete(thesisId)
    setDeleteDialogOpen(true)
  }, [])

  const confirmDelete = useCallback(async () => {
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
    handleCreate,
    openDeleteDialog,
    confirmDelete,
    handleViewAnalysis,
    handleTriggerAnalysis,
  }
}
