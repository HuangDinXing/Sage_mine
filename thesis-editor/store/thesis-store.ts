"use client"

import { create } from "zustand"
import { persist } from "zustand/middleware"
import { type Thesis, createEmptyThesis } from "@/models/thesis"
import { type Author, createAuthor } from "@/models/author"
import { createKeyword } from "@/models/keyword"
import { createReference } from "@/models/reference"

interface ThesisState {
  thesis: Thesis
  hasUnsavedChanges: boolean
  contentVersions: {
    id: string
    content: string
    timestamp: Date
    label: string
  }[]
  selectedVersionIds: {
    original: string | null
    modified: string | null
  }

  // Thesis actions
  setTitle: (title: string) => void
  setContent: (content: string) => void
  saveThesis: () => void
  saveContentVersion: (label?: string) => void
  setSelectedVersionIds: (original: string | null, modified: string | null) => void

  // Author actions
  addAuthor: () => void
  updateAuthor: (id: string, field: keyof Author, value: string) => void
  removeAuthor: (id: string) => void
  moveAuthor: (id: string, direction: "up" | "down") => void
  reorderAuthors: (sourceIndex: number, targetIndex: number) => void

  // Keyword actions
  addKeyword: () => void
  updateKeyword: (id: string, value: string) => void
  removeKeyword: (id: string) => void
  moveKeyword: (id: string, direction: "up" | "down") => void
  reorderKeywords: (sourceIndex: number, targetIndex: number) => void

  // Reference actions
  addReference: () => void
  updateReference: (id: string, citation: string) => void
  removeReference: (id: string) => void
  moveReference: (id: string, direction: "up" | "down") => void
  reorderReferences: (sourceIndex: number, targetIndex: number) => void
}

// Initialize with default data
const DEFAULT_THESIS = createEmptyThesis()
DEFAULT_THESIS.authors = [createAuthor()]
DEFAULT_THESIS.keywords = [createKeyword()]
DEFAULT_THESIS.references = [createReference()]
DEFAULT_THESIS.content = `# Hello, World!

This is a **Markdown** editor with _formatting_.

## Features
- Markdown Preview
- DOCX Export
- AI Chat Interface
- Markdown Editing
- LaTeX Support: $E = mc^2$
- Table Editor
- Diff Viewer

### Code Example
\`\`\`javascript
function hello() {
  console.log("Hello, world!");
}
\`\`\`

> This is a blockquote.

![Image](https://placeholder.svg?height=100&width=200)

## LaTeX Example
$$
\\frac{d}{dx}\\left( \\int_{0}^{x} f(u)\\,du\\right)=f(x)
$$

## Table Example
| Header 1 | Header 2 | Header 3 |
|----------|----------|----------|
| Cell 1   | Cell 2   | Cell 3   |
| Cell 4   | Cell 5   | Cell 6   |
`

export const useThesisStore = create<ThesisState>()(
  persist(
    (set, get) => ({
      thesis: DEFAULT_THESIS,
      hasUnsavedChanges: false,
      contentVersions: [
        {
          id: "initial",
          content: DEFAULT_THESIS.content,
          timestamp: new Date(),
          label: "Initial Version",
        },
      ],
      selectedVersionIds: {
        original: null,
        modified: null,
      },

      // Thesis actions
      setTitle: title => {
        set(state => ({
          thesis: { ...state.thesis, title, lastModified: new Date() },
          hasUnsavedChanges: true,
        }))
      },

      setContent: content => {
        if (typeof content !== "string") {
          console.error("Invalid content type provided to setContent:", typeof content)
          return
        }

        set(state => ({
          thesis: { ...state.thesis, content, lastModified: new Date() },
          hasUnsavedChanges: true,
        }))
      },

      saveThesis: () => {
        set(state => ({
          thesis: { ...state.thesis, lastModified: new Date() },
          hasUnsavedChanges: false,
        }))
      },

      saveContentVersion: label => {
        const versionLabel = label || `Version ${new Date().toLocaleString()}`
        const versionId = Date.now().toString()

        set(state => ({
          contentVersions: [
            ...state.contentVersions,
            {
              id: versionId,
              content: state.thesis.content,
              timestamp: new Date(),
              label: versionLabel,
            },
          ],
          // Automatically select the new version as the modified version for comparison
          selectedVersionIds: {
            ...state.selectedVersionIds,
            modified: versionId,
          },
        }))
      },

      setSelectedVersionIds: (original, modified) => {
        set(state => ({
          selectedVersionIds: {
            original,
            modified,
          },
        }))
      },

      // Author actions
      addAuthor: () => {
        set(state => {
          const newAuthor = createAuthor()
          return {
            thesis: {
              ...state.thesis,
              authors: [...state.thesis.authors, newAuthor],
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      updateAuthor: (id, field, value) => {
        set(state => ({
          thesis: {
            ...state.thesis,
            authors: state.thesis.authors.map(author =>
              author.id === id ? { ...author, [field]: value } : author
            ),
            lastModified: new Date(),
          },
          hasUnsavedChanges: true,
        }))
      },

      removeAuthor: id => {
        set(state => {
          if (state.thesis.authors.length <= 1) return state
          return {
            thesis: {
              ...state.thesis,
              authors: state.thesis.authors.filter(author => author.id !== id),
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      moveAuthor: (id, direction) => {
        set(state => {
          const index = state.thesis.authors.findIndex(author => author.id === id)
          if (
            (direction === "up" && index === 0) ||
            (direction === "down" && index === state.thesis.authors.length - 1)
          ) {
            return state
          }

          const newIndex = direction === "up" ? index - 1 : index + 1
          const newAuthors = [...state.thesis.authors]
          const [movedAuthor] = newAuthors.splice(index, 1)
          newAuthors.splice(newIndex, 0, movedAuthor)

          return {
            thesis: {
              ...state.thesis,
              authors: newAuthors,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      reorderAuthors: (sourceIndex, targetIndex) => {
        set(state => {
          const newAuthors = [...state.thesis.authors]
          const [movedAuthor] = newAuthors.splice(sourceIndex, 1)
          newAuthors.splice(targetIndex, 0, movedAuthor)

          return {
            thesis: {
              ...state.thesis,
              authors: newAuthors,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      // Keyword actions
      addKeyword: () => {
        set(state => {
          const newKeyword = createKeyword()
          return {
            thesis: {
              ...state.thesis,
              keywords: [...state.thesis.keywords, newKeyword],
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      updateKeyword: (id, value) => {
        set(state => ({
          thesis: {
            ...state.thesis,
            keywords: state.thesis.keywords.map(keyword =>
              keyword.id === id ? { ...keyword, value } : keyword
            ),
            lastModified: new Date(),
          },
          hasUnsavedChanges: true,
        }))
      },

      removeKeyword: id => {
        set(state => {
          if (state.thesis.keywords.length <= 1) return state
          return {
            thesis: {
              ...state.thesis,
              keywords: state.thesis.keywords.filter(keyword => keyword.id !== id),
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      moveKeyword: (id, direction) => {
        set(state => {
          const index = state.thesis.keywords.findIndex(keyword => keyword.id === id)
          if (
            (direction === "up" && index === 0) ||
            (direction === "down" && index === state.thesis.keywords.length - 1)
          ) {
            return state
          }

          const newIndex = direction === "up" ? index - 1 : index + 1
          const newKeywords = [...state.thesis.keywords]
          const [movedKeyword] = newKeywords.splice(index, 1)
          newKeywords.splice(newIndex, 0, movedKeyword)

          return {
            thesis: {
              ...state.thesis,
              keywords: newKeywords,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      reorderKeywords: (sourceIndex, targetIndex) => {
        set(state => {
          const newKeywords = [...state.thesis.keywords]
          const [movedKeyword] = newKeywords.splice(sourceIndex, 1)
          newKeywords.splice(targetIndex, 0, movedKeyword)

          return {
            thesis: {
              ...state.thesis,
              keywords: newKeywords,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      // Reference actions
      addReference: () => {
        set(state => {
          const newReference = createReference()
          return {
            thesis: {
              ...state.thesis,
              references: [...state.thesis.references, newReference],
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      updateReference: (id, citation) => {
        set(state => ({
          thesis: {
            ...state.thesis,
            references: state.thesis.references.map(reference =>
              reference.id === id ? { ...reference, citation } : reference
            ),
            lastModified: new Date(),
          },
          hasUnsavedChanges: true,
        }))
      },

      removeReference: id => {
        set(state => {
          if (state.thesis.references.length <= 1) return state
          return {
            thesis: {
              ...state.thesis,
              references: state.thesis.references.filter(reference => reference.id !== id),
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      moveReference: (id, direction) => {
        set(state => {
          const index = state.thesis.references.findIndex(reference => reference.id === id)
          if (
            (direction === "up" && index === 0) ||
            (direction === "down" && index === state.thesis.references.length - 1)
          ) {
            return state
          }

          const newIndex = direction === "up" ? index - 1 : index + 1
          const newReferences = [...state.thesis.references]
          const [movedReference] = newReferences.splice(index, 1)
          newReferences.splice(newIndex, 0, movedReference)

          return {
            thesis: {
              ...state.thesis,
              references: newReferences,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },

      reorderReferences: (sourceIndex, targetIndex) => {
        set(state => {
          const newReferences = [...state.thesis.references]
          const [movedReference] = newReferences.splice(sourceIndex, 1)
          newReferences.splice(targetIndex, 0, movedReference)

          return {
            thesis: {
              ...state.thesis,
              references: newReferences,
              lastModified: new Date(),
            },
            hasUnsavedChanges: true,
          }
        })
      },
    }),
    {
      name: "thesis-storage",
    }
  )
)
