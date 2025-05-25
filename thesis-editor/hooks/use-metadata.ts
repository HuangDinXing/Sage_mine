"use client"

import { useState, useCallback } from "react"
import type { DocumentMetadata, Author } from "@/config/app-config"

const DEFAULT_METADATA: DocumentMetadata = {
  title: "Untitled Document",
  authors: [{ id: "1", name: "", email: "" }],
  keywords: [""],
  references: [""],
}

export function useMetadata(initialMetadata: DocumentMetadata = DEFAULT_METADATA) {
  const [metadata, setMetadata] = useState<DocumentMetadata>(initialMetadata)
  const [draggedItemType, setDraggedItemType] = useState<
    "authors" | "keywords" | "references" | null
  >(null)
  const [draggedItemIndex, setDraggedItemIndex] = useState<number | null>(null)
  const [dragOverItemIndex, setDragOverItemIndex] = useState<number | null>(null)

  // Update metadata
  const updateMetadata = useCallback((newMetadata: Partial<DocumentMetadata>) => {
    setMetadata(prev => ({
      ...prev,
      ...newMetadata,
    }))
  }, [])

  // Drag and drop handlers
  const handleDragStart = useCallback(
    (type: "authors" | "keywords" | "references", index: number) => {
      setDraggedItemType(type)
      setDraggedItemIndex(index)
    },
    []
  )

  const handleDragEnter = useCallback((index: number) => {
    setDragOverItemIndex(index)
  }, [])

  const handleDragEnd = useCallback(() => {
    if (
      draggedItemType &&
      draggedItemIndex !== null &&
      dragOverItemIndex !== null &&
      draggedItemIndex !== dragOverItemIndex
    ) {
      // Reorder the items
      setMetadata(prev => {
        if (draggedItemType === "authors") {
          const newAuthors = [...prev.authors]
          const [movedItem] = newAuthors.splice(draggedItemIndex, 1)
          newAuthors.splice(dragOverItemIndex, 0, movedItem)
          return { ...prev, authors: newAuthors }
        } else if (draggedItemType === "keywords") {
          const newKeywords = [...prev.keywords]
          const [movedItem] = newKeywords.splice(draggedItemIndex, 1)
          newKeywords.splice(dragOverItemIndex, 0, movedItem)
          return { ...prev, keywords: newKeywords }
        } else if (draggedItemType === "references") {
          const newReferences = [...prev.references]
          const [movedItem] = newReferences.splice(draggedItemIndex, 1)
          newReferences.splice(dragOverItemIndex, 0, movedItem)
          return { ...prev, references: newReferences }
        }
        return prev
      })
    }

    // Reset drag state
    setDraggedItemType(null)
    setDraggedItemIndex(null)
    setDragOverItemIndex(null)
  }, [draggedItemType, draggedItemIndex, dragOverItemIndex])

  // Author management functions
  const addAuthor = useCallback(() => {
    setMetadata(prev => ({
      ...prev,
      authors: [...prev.authors, { id: Date.now().toString(), name: "", email: "" }],
    }))
  }, [])

  const updateAuthor = useCallback((id: string, field: keyof Author, value: string) => {
    setMetadata(prev => ({
      ...prev,
      authors: prev.authors.map(author =>
        author.id === id ? { ...author, [field]: value } : author
      ),
    }))
  }, [])

  const removeAuthor = useCallback((id: string) => {
    setMetadata(prev => {
      if (prev.authors.length <= 1) return prev
      return {
        ...prev,
        authors: prev.authors.filter(author => author.id !== id),
      }
    })
  }, [])

  const moveAuthor = useCallback((id: string, direction: "up" | "down") => {
    setMetadata(prev => {
      const index = prev.authors.findIndex(author => author.id === id)
      if (
        (direction === "up" && index === 0) ||
        (direction === "down" && index === prev.authors.length - 1)
      ) {
        return prev
      }

      const newIndex = direction === "up" ? index - 1 : index + 1
      const newAuthors = [...prev.authors]
      const [movedAuthor] = newAuthors.splice(index, 1)
      newAuthors.splice(newIndex, 0, movedAuthor)

      return {
        ...prev,
        authors: newAuthors,
      }
    })
  }, [])

  // Keyword management functions
  const addKeyword = useCallback(() => {
    setMetadata(prev => ({
      ...prev,
      keywords: [...prev.keywords, ""],
    }))
  }, [])

  const updateKeyword = useCallback((index: number, value: string) => {
    setMetadata(prev => {
      const newKeywords = [...prev.keywords]
      newKeywords[index] = value
      return {
        ...prev,
        keywords: newKeywords,
      }
    })
  }, [])

  const removeKeyword = useCallback((index: number) => {
    setMetadata(prev => {
      if (prev.keywords.length <= 1) return prev
      return {
        ...prev,
        keywords: prev.keywords.filter((_, i) => i !== index),
      }
    })
  }, [])

  const moveKeyword = useCallback((index: number, direction: "up" | "down") => {
    setMetadata(prev => {
      if (
        (direction === "up" && index === 0) ||
        (direction === "down" && index === prev.keywords.length - 1)
      ) {
        return prev
      }

      const newIndex = direction === "up" ? index - 1 : index + 1
      const newKeywords = [...prev.keywords]
      const [movedKeyword] = newKeywords.splice(index, 1)
      newKeywords.splice(newIndex, 0, movedKeyword)

      return {
        ...prev,
        keywords: newKeywords,
      }
    })
  }, [])

  // Reference management functions
  const addReference = useCallback(() => {
    setMetadata(prev => ({
      ...prev,
      references: [...prev.references, ""],
    }))
  }, [])

  const updateReference = useCallback((index: number, value: string) => {
    setMetadata(prev => {
      const newReferences = [...prev.references]
      newReferences[index] = value
      return {
        ...prev,
        references: newReferences,
      }
    })
  }, [])

  const removeReference = useCallback((index: number) => {
    setMetadata(prev => {
      if (prev.references.length <= 1) return prev
      return {
        ...prev,
        references: prev.references.filter((_, i) => i !== index),
      }
    })
  }, [])

  const moveReference = useCallback((index: number, direction: "up" | "down") => {
    setMetadata(prev => {
      if (
        (direction === "up" && index === 0) ||
        (direction === "down" && index === prev.references.length - 1)
      ) {
        return prev
      }

      const newIndex = direction === "up" ? index - 1 : index + 1
      const newReferences = [...prev.references]
      const [movedReference] = newReferences.splice(index, 1)
      newReferences.splice(newIndex, 0, movedReference)

      return {
        ...prev,
        references: newReferences,
      }
    })
  }, [])

  return {
    metadata,
    updateMetadata,
    dragState: {
      draggedItemType,
      draggedItemIndex,
      dragOverItemIndex,
      handleDragStart,
      handleDragEnter,
      handleDragEnd,
    },
    authorActions: {
      addAuthor,
      updateAuthor,
      removeAuthor,
      moveAuthor,
    },
    keywordActions: {
      addKeyword,
      updateKeyword,
      removeKeyword,
      moveKeyword,
    },
    referenceActions: {
      addReference,
      updateReference,
      removeReference,
      moveReference,
    },
  }
}
