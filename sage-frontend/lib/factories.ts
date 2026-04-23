// Factory functions for creating domain model instances
import type {
  Author,
  AuthorCreate,
  Keyword,
  KeywordCreate,
  Reference,
  ReferenceCreate,
  ThesisCreate,
} from "@/types/models"

export const createAuthor = (name = "", email = ""): AuthorCreate => ({
  name,
  email,
})

export const createFullAuthor = (name = "", email = "", thesisId = ""): Author => ({
  id: crypto.randomUUID(),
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
  id: crypto.randomUUID(),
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
  id: crypto.randomUUID(),
  thesis_id: thesisId,
  entry_type,
  cite_key,
  created_at: new Date(),
  updated_at: new Date(),
})

export const createEmptyThesis = (): ThesisCreate => ({
  title: "Untitled Document",
  content: "",
  abstract: "",
  acknowledgement: "",
  authors: [],
  keywords: [],
  references: [],
})
