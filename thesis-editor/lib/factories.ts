// Factory functions for creating domain model instances
import type { Author, Image, ImageType, Keyword, Reference, Thesis } from "@/types"

export const createAuthor = (name = "", email = ""): Author => ({
  id: crypto.randomUUID(),
  name,
  email,
})

export const createReference = (citation = ""): Reference => ({
  id: crypto.randomUUID(),
  citation,
})

export const createKeyword = (value = ""): Keyword => ({
  id: crypto.randomUUID(),
  value,
})

export const createImage = (src: string, alt: string, type: ImageType): Image => ({
  id: crypto.randomUUID(),
  src,
  alt,
  type,
  timestamp: new Date(),
})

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
