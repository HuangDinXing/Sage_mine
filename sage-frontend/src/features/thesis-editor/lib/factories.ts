// Factory functions for thesis-editor domain instances
import type { Author, Keyword } from "@/types/thesis"

export const createFullAuthor = (name = "", email = "", thesisId = ""): Author => ({
  id: crypto.randomUUID(),
  thesis_id: thesisId,
  name,
  email,
  created_at: new Date(),
  updated_at: new Date(),
})

export const createFullKeyword = (name = "", thesisId = ""): Keyword => ({
  id: crypto.randomUUID(),
  thesis_id: thesisId,
  name,
  created_at: new Date(),
  updated_at: new Date(),
})
