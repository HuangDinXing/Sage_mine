import type { Author } from "./author"
import type { Reference } from "./reference"
import type { Keyword } from "./keyword"

export interface Thesis {
  id: string
  title: string
  content: string
  authors: Author[]
  keywords: Keyword[]
  references: Reference[]
  lastModified: Date
  createdAt: Date
}

export const createEmptyThesis = (): Thesis => ({
  id: crypto.randomUUID(),
  title: "Untitled Document",
  content: "",
  authors: [],
  keywords: [],
  references: [],
  lastModified: new Date(),
  createdAt: new Date(),
})
