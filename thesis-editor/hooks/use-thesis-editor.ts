"use client"

import { createFullAuthor, createFullKeyword, createFullReference } from "@/lib/factories"
import type { Author, Thesis } from "@/types"
import { useCallback, useEffect, useState } from "react"
import { useThesis } from "./use-thesis"
import { useToast } from "./use-toast"

interface UseThesisEditorOptions {
  thesisId?: string
  autosaveInterval?: number
}

export function useThesisEditor({
  thesisId,
  autosaveInterval = 30000, // 30 seconds
}: UseThesisEditorOptions = {}) {
  const { getThesis, updateThesis } = useThesis()
  const { toast } = useToast()

  // Local state for editing
  const [localThesis, setLocalThesis] = useState<Thesis | null>(null)
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)
  const [isLoading, setIsLoading] = useState(false)

  // Get thesis data from API
  const thesisQuery = getThesis(thesisId || "")

  // Load thesis data when it changes
  useEffect(() => {
    if (thesisQuery.data) {
      setLocalThesis(thesisQuery.data)
      setHasUnsavedChanges(false)
    }
  }, [thesisQuery.data])

  // Auto-save effect
  useEffect(() => {
    if (!hasUnsavedChanges || !thesisId || !localThesis) return

    const interval = setInterval(() => {
      handleSave()
    }, autosaveInterval)

    return () => clearInterval(interval)
  }, [hasUnsavedChanges, thesisId, localThesis, autosaveInterval])

  // Draft persistence in localStorage
  useEffect(() => {
    if (localThesis && hasUnsavedChanges) {
      localStorage.setItem(`thesis-draft-${thesisId}`, JSON.stringify(localThesis))
    }
  }, [localThesis, hasUnsavedChanges, thesisId])

  // Load draft on mount
  useEffect(() => {
    if (thesisId) {
      const draft = localStorage.getItem(`thesis-draft-${thesisId}`)
      if (draft && !thesisQuery.data) {
        try {
          const parsedDraft = JSON.parse(draft)
          setLocalThesis(parsedDraft)
          setHasUnsavedChanges(true)
        } catch (error) {
          console.error("Failed to parse draft:", error)
        }
      }
    }
  }, [thesisId, thesisQuery.data])

  // Helper to update thesis and mark as changed
  const updateLocalThesis = useCallback((updater: (thesis: Thesis) => Thesis) => {
    setLocalThesis(prev => {
      if (!prev) return prev
      const updated = updater(prev)
      setHasUnsavedChanges(true)
      return updated
    })
  }, [])

  // Save function
  const handleSave = useCallback(async () => {
    if (!localThesis || !thesisId || !updateThesis) return false

    setIsLoading(true)
    try {
      const success = await updateThesis(thesisId, {
        title: localThesis.title,
        content: localThesis.content,
      })

      if (success) {
        setHasUnsavedChanges(false)
        localStorage.removeItem(`thesis-draft-${thesisId}`)
        toast({
          title: "Document saved",
          description: "Your document has been saved successfully.",
        })
      } else {
        toast({
          title: "Save failed",
          description: "Failed to save the document. Please try again.",
          variant: "destructive",
        })
      }
      return success
    } catch (error) {
      console.error("Save error:", error)
      toast({
        title: "Save failed",
        description: "Failed to save the document. Please try again.",
        variant: "destructive",
      })
      return false
    } finally {
      setIsLoading(false)
    }
  }, [localThesis, thesisId, updateThesis, toast])

  // Content management
  const setTitle = useCallback(
    (title: string) => {
      updateLocalThesis(thesis => ({ ...thesis, title }))
    },
    [updateLocalThesis]
  )

  const setContent = useCallback(
    (content: string) => {
      updateLocalThesis(thesis => ({ ...thesis, content }))
    },
    [updateLocalThesis]
  )

  // Author management
  const addAuthor = useCallback(() => {
    if (!localThesis) return
    updateLocalThesis(thesis => ({
      ...thesis,
      authors: [...thesis.authors, createFullAuthor("", "", thesis.id)],
    }))
  }, [localThesis, updateLocalThesis])

  const updateAuthor = useCallback(
    (id: string, field: keyof Author, value: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        authors: thesis.authors.map(author =>
          author.id === id ? { ...author, [field]: value } : author
        ),
      }))
    },
    [updateLocalThesis]
  )

  const removeAuthor = useCallback(
    (id: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        authors: thesis.authors.filter(author => author.id !== id),
      }))
    },
    [updateLocalThesis]
  )

  const moveAuthor = useCallback(
    (id: string, direction: "up" | "down") => {
      updateLocalThesis(thesis => {
        const index = thesis.authors.findIndex(author => author.id === id)
        if (
          (direction === "up" && index === 0) ||
          (direction === "down" && index === thesis.authors.length - 1)
        ) {
          return thesis
        }

        const newIndex = direction === "up" ? index - 1 : index + 1
        const newAuthors = [...thesis.authors]
        const [movedAuthor] = newAuthors.splice(index, 1)
        newAuthors.splice(newIndex, 0, movedAuthor)
        return { ...thesis, authors: newAuthors }
      })
    },
    [updateLocalThesis]
  )

  const reorderAuthors = useCallback(
    (sourceIndex: number, targetIndex: number) => {
      updateLocalThesis(thesis => {
        const newAuthors = [...thesis.authors]
        const [movedAuthor] = newAuthors.splice(sourceIndex, 1)
        newAuthors.splice(targetIndex, 0, movedAuthor)
        return { ...thesis, authors: newAuthors }
      })
    },
    [updateLocalThesis]
  )

  // Keyword management
  const addKeyword = useCallback(() => {
    if (!localThesis) return
    updateLocalThesis(thesis => ({
      ...thesis,
      keywords: [...thesis.keywords, createFullKeyword("", thesis.id)],
    }))
  }, [localThesis, updateLocalThesis])

  const updateKeyword = useCallback(
    (id: string, name: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        keywords: thesis.keywords.map(keyword =>
          keyword.id === id ? { ...keyword, name } : keyword
        ),
      }))
    },
    [updateLocalThesis]
  )

  const removeKeyword = useCallback(
    (id: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        keywords: thesis.keywords.filter(keyword => keyword.id !== id),
      }))
    },
    [updateLocalThesis]
  )

  const moveKeyword = useCallback(
    (id: string, direction: "up" | "down") => {
      updateLocalThesis(thesis => {
        const index = thesis.keywords.findIndex(keyword => keyword.id === id)
        if (
          (direction === "up" && index === 0) ||
          (direction === "down" && index === thesis.keywords.length - 1)
        ) {
          return thesis
        }

        const newIndex = direction === "up" ? index - 1 : index + 1
        const newKeywords = [...thesis.keywords]
        const [movedKeyword] = newKeywords.splice(index, 1)
        newKeywords.splice(newIndex, 0, movedKeyword)
        return { ...thesis, keywords: newKeywords }
      })
    },
    [updateLocalThesis]
  )

  const reorderKeywords = useCallback(
    (sourceIndex: number, targetIndex: number) => {
      updateLocalThesis(thesis => {
        const newKeywords = [...thesis.keywords]
        const [movedKeyword] = newKeywords.splice(sourceIndex, 1)
        newKeywords.splice(targetIndex, 0, movedKeyword)
        return { ...thesis, keywords: newKeywords }
      })
    },
    [updateLocalThesis]
  )

  // Reference management
  const addReference = useCallback(() => {
    if (!localThesis) return
    updateLocalThesis(thesis => ({
      ...thesis,
      references: [...thesis.references, createFullReference("article", "", thesis.id)],
    }))
  }, [localThesis, updateLocalThesis])

  const updateReference = useCallback(
    (id: string, cite_key: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        references: thesis.references.map(reference =>
          reference.id === id ? { ...reference, cite_key } : reference
        ),
      }))
    },
    [updateLocalThesis]
  )

  const removeReference = useCallback(
    (id: string) => {
      updateLocalThesis(thesis => ({
        ...thesis,
        references: thesis.references.filter(reference => reference.id !== id),
      }))
    },
    [updateLocalThesis]
  )

  const moveReference = useCallback(
    (id: string, direction: "up" | "down") => {
      updateLocalThesis(thesis => {
        const index = thesis.references.findIndex(reference => reference.id === id)
        if (
          (direction === "up" && index === 0) ||
          (direction === "down" && index === thesis.references.length - 1)
        ) {
          return thesis
        }

        const newIndex = direction === "up" ? index - 1 : index + 1
        const newReferences = [...thesis.references]
        const [movedReference] = newReferences.splice(index, 1)
        newReferences.splice(newIndex, 0, movedReference)
        return { ...thesis, references: newReferences }
      })
    },
    [updateLocalThesis]
  )

  const reorderReferences = useCallback(
    (sourceIndex: number, targetIndex: number) => {
      updateLocalThesis(thesis => {
        const newReferences = [...thesis.references]
        const [movedReference] = newReferences.splice(sourceIndex, 1)
        newReferences.splice(targetIndex, 0, movedReference)
        return { ...thesis, references: newReferences }
      })
    },
    [updateLocalThesis]
  )

  return {
    // Data
    thesis: localThesis,
    hasUnsavedChanges,
    isLoading: isLoading || thesisQuery.isLoading,
    error: thesisQuery.error,

    // Actions
    handleSave,
    setTitle,
    setContent,

    // Author actions
    addAuthor,
    updateAuthor,
    removeAuthor,
    moveAuthor,
    reorderAuthors,

    // Keyword actions
    addKeyword,
    updateKeyword,
    removeKeyword,
    moveKeyword,
    reorderKeywords,

    // Reference actions
    addReference,
    updateReference,
    removeReference,
    moveReference,
    reorderReferences,
  }
}
