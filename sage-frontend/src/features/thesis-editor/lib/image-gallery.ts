import { generateSlug } from "@/features/thesis-editor/lib/slug"
import type { Image } from "@/features/thesis-editor/types/image"

export type CopyKind = "md" | "link"
export type SortKey = "newest" | "oldest" | "name"

export interface CopiedState {
  id: string
  kind: CopyKind
}

// Returns "" when the image has no timestamp so callers can hide the date row
// rather than fabricate today's date.
export const formatImageDate = (image: Image): string => {
  if (image.created_at == null) return ""
  return new Date(image.created_at).toLocaleDateString()
}

// The Markdown we copy doubles as the reference marker we later scan thesis
// content for, so an image counts as "referenced" once this URL appears there.
export const buildImageMarkdown = (image: Image): string => {
  const slug = generateSlug(image.alt !== "" ? image.alt : "image")
  return `![${image.alt}](${image.url}){#fig:${slug}}`
}

export const sortImages = (images: Image[], sort: SortKey): Image[] => {
  const time = (image: Image): number =>
    image.created_at != null ? new Date(image.created_at).getTime() : 0
  return [...images].sort((a, b) => {
    if (sort === "name") return a.alt.localeCompare(b.alt)
    return sort === "newest" ? time(b) - time(a) : time(a) - time(b)
  })
}
