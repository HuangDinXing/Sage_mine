// Factory functions for creating domain model instances
import { randomUUID } from "crypto"

import type {
  Author,
  AuthorCreate,
  Image,
  ImageType,
  Keyword,
  KeywordCreate,
  Reference,
  ReferenceCreate,
  Thesis,
  ThesisCreate,
} from "@/types/models"

export const createAuthor = (name = "", email = ""): AuthorCreate => ({
  name,
  email,
})

export const createFullAuthor = (name = "", email = "", thesisId = ""): Author => ({
  id: randomUUID(),
  thesis_id: thesisId,
  name,
  email,
  created_at: new Date(),
  updated_at: new Date(),
})

export const createKeyword = (name = ""): KeywordCreate => ({
  name,
})

export const createFullKeyword = (name = "", thesisId = ""): Keyword => ({
  id: randomUUID(),
  thesis_id: thesisId,
  name,
  created_at: new Date(),
  updated_at: new Date(),
})

export const createReference = (entry_type = "article", cite_key = ""): ReferenceCreate => ({
  entry_type,
  cite_key,
})

export const createFullReference = (
  entry_type = "article",
  cite_key = "",
  thesisId = ""
): Reference => ({
  id: randomUUID(),
  thesis_id: thesisId,
  entry_type,
  cite_key,
  created_at: new Date(),
  updated_at: new Date(),
})

export const createImage = (src: string, alt: string, type: ImageType): Image => ({
  id: randomUUID(),
  src,
  alt,
  type,
  timestamp: new Date(),
})

export const createEmptyThesis = (): ThesisCreate => ({
  title: "Untitled Document",
  content: "",
  authors: [],
  keywords: [],
  references: [],
})

export const createFullThesis = (title = "Untitled Document", content = ""): Thesis => {
  const thesisId = randomUUID()
  return {
    id: thesisId,
    title,
    content,
    created_at: new Date(),
    updated_at: new Date(),
    authors: [createFullAuthor("", "", thesisId)],
    keywords: [createFullKeyword("", thesisId)],
    references: [createFullReference("article", "", thesisId)],
  }
}
