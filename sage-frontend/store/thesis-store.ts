"use client"

import { create } from "zustand"

import { createFullAuthor, createFullKeyword, createFullReference } from "@/lib/factories"
import type { Author, Keyword, Reference, Thesis } from "@/types"

export type SaveStatus = "idle" | "saving" | "saved" | "error"

export interface ThesisState {
  // Data
  currentThesis: Thesis | null
  hasUnsavedChanges: boolean
  saveStatus: SaveStatus
  lastSavedAt: number | null

  // Actions
  setCurrentThesis: (thesis: Thesis | null) => void
  setHasUnsavedChanges: (hasChanges: boolean) => void
  setSaveStatus: (status: SaveStatus) => void
  updateThesis: (updater: (thesis: Thesis) => Thesis) => void

  // Content operations
  setTitle: (title: string) => void
  setContent: (content: string) => void
  setAbstract: (abstract: string) => void
  setAcknowledgement: (acknowledgement: string) => void

  // Author operations
  addAuthor: () => void
  removeAuthor: (id: string) => void
  moveAuthor: (id: string, direction: "up" | "down") => void
  updateAuthors: (newAuthors: Author[]) => void

  // Keyword operations
  addKeyword: () => void
  removeKeyword: (id: string) => void
  moveKeyword: (id: string, direction: "up" | "down") => void
  updateKeywords: (newKeywords: Keyword[]) => void

  // Reference operations
  addReference: () => void
  removeReference: (id: string) => void
  moveReference: (id: string, direction: "up" | "down") => void
  updateReferences: (newReferences: Reference[]) => void
}

export const useThesisStore = create<ThesisState>()((set, get) => ({
  // Initial state
  currentThesis: null,
  hasUnsavedChanges: false,
  saveStatus: "idle",
  lastSavedAt: null,

  // Basic setters
  setCurrentThesis: thesis => {
    set({ currentThesis: thesis, hasUnsavedChanges: false })
  },

  setHasUnsavedChanges: hasChanges => {
    set({ hasUnsavedChanges: hasChanges })
  },

  setSaveStatus: status => {
    set(
      status === "saved" ? { saveStatus: status, lastSavedAt: Date.now() } : { saveStatus: status }
    )
  },

  updateThesis: updater => {
    const { currentThesis } = get()
    if (currentThesis == null) return

    const updatedThesis = updater(currentThesis)
    set({
      currentThesis: updatedThesis,
      hasUnsavedChanges: true,
    })
  },

  // Content operations
  setTitle: title => {
    get().updateThesis(thesis => ({ ...thesis, title }))
  },

  setContent: content => {
    get().updateThesis(thesis => ({ ...thesis, content }))
  },

  setAbstract: abstract => {
    get().updateThesis(thesis => ({ ...thesis, abstract }))
  },

  setAcknowledgement: acknowledgement => {
    get().updateThesis(thesis => ({ ...thesis, acknowledgement }))
  },

  // Author operations
  addAuthor: () => {
    const { currentThesis } = get()
    if (currentThesis == null) return

    get().updateThesis(thesis => ({
      ...thesis,
      authors: [...thesis.authors, createFullAuthor("", "", thesis.id)],
    }))
  },

  removeAuthor: id => {
    get().updateThesis(thesis => ({
      ...thesis,
      authors: thesis.authors.filter(author => author.id !== id),
    }))
  },

  moveAuthor: (id, direction) => {
    get().updateThesis(thesis => {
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

  updateAuthors: newAuthors => {
    get().updateThesis(thesis => ({
      ...thesis,
      authors: newAuthors,
    }))
  },

  // Keyword operations
  addKeyword: () => {
    const { currentThesis } = get()
    if (currentThesis == null) return

    get().updateThesis(thesis => ({
      ...thesis,
      keywords: [...thesis.keywords, createFullKeyword("", thesis.id)],
    }))
  },

  removeKeyword: id => {
    get().updateThesis(thesis => ({
      ...thesis,
      keywords: thesis.keywords.filter(keyword => keyword.id !== id),
    }))
  },

  moveKeyword: (id, direction) => {
    get().updateThesis(thesis => {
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

  updateKeywords: newKeywords => {
    get().updateThesis(thesis => ({
      ...thesis,
      keywords: newKeywords,
    }))
  },

  // Reference operations
  addReference: () => {
    const { currentThesis } = get()
    if (currentThesis == null) return

    get().updateThesis(thesis => ({
      ...thesis,
      references: [...thesis.references, createFullReference("article", "", thesis.id)],
    }))
  },

  removeReference: id => {
    get().updateThesis(thesis => ({
      ...thesis,
      references: thesis.references.filter(reference => reference.id !== id),
    }))
  },

  moveReference: (id, direction) => {
    get().updateThesis(thesis => {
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

  updateReferences: newReferences => {
    get().updateThesis(thesis => ({
      ...thesis,
      references: newReferences,
    }))
  },
}))
