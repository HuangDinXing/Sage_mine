export const CONTENT_PREVIEW_LENGTH = 100
export const MAX_VISIBLE_AUTHORS = 2
export const MAX_VISIBLE_KEYWORDS = 3

export function getPreview(content?: string, length = CONTENT_PREVIEW_LENGTH) {
  if (!content) return ""
  const cleaned = content.replace(/[#*`[\]]/gu, "")
  return cleaned.substring(0, length) + (cleaned.length > length ? "..." : "")
}

export const safeLen = <T>(arr?: T[]) => arr?.length ?? 0

export default getPreview
