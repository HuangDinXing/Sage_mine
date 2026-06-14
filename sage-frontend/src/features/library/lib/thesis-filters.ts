import type { ReviewTaskStatus, Thesis } from "@/types"

export const THESIS_STATUS_FILTERS = [
  "all",
  "notAnalyzed",
  "inProgress",
  "completed",
  "failed",
] as const

export type ThesisStatusFilter = (typeof THESIS_STATUS_FILTERS)[number]

export const THESIS_SORT_OPTIONS = ["updated", "created", "title"] as const

export type ThesisSortOption = (typeof THESIS_SORT_OPTIONS)[number]

export const isThesisStatusFilter = (value: string): value is ThesisStatusFilter =>
  (THESIS_STATUS_FILTERS as readonly string[]).includes(value)

export const isThesisSortOption = (value: string): value is ThesisSortOption =>
  (THESIS_SORT_OPTIONS as readonly string[]).includes(value)

const STATUS_GROUPS = new Map<
  Exclude<ThesisStatusFilter, "all" | "notAnalyzed">,
  ReviewTaskStatus[]
>([
  ["inProgress", ["pending", "processing", "paused"]],
  ["completed", ["completed", "stopped"]],
  ["failed", ["failed"]],
])

export function matchesStatusFilter(thesis: Thesis, filter: ThesisStatusFilter): boolean {
  // The API serializes a missing review task as null, despite the optional type
  const task = thesis.review_task ?? undefined
  if (filter === "all") return true
  if (filter === "notAnalyzed") return task === undefined
  if (task === undefined) return false
  return STATUS_GROUPS.get(filter)?.includes(task.status) ?? false
}

export function matchesSearchQuery(thesis: Thesis, query: string): boolean {
  const q = query.trim().toLowerCase()
  if (q === "") return true
  const haystack = [
    thesis.title,
    ...thesis.authors.map((a) => a.name),
    ...thesis.keywords.map((k) => k.name),
  ]
  return haystack.some((text) => text.toLowerCase().includes(q))
}

const toTime = (value: Date | undefined): number =>
  value === undefined ? 0 : new Date(value).getTime()

export function filterAndSortTheses(
  theses: Thesis[],
  { query, status, sort }: { query: string; status: ThesisStatusFilter; sort: ThesisSortOption }
): Thesis[] {
  const filtered = theses.filter(
    (thesis) => matchesStatusFilter(thesis, status) && matchesSearchQuery(thesis, query)
  )

  return filtered.sort((a, b) => {
    switch (sort) {
      case "created":
        return toTime(b.created_at) - toTime(a.created_at)
      case "title":
        return a.title.localeCompare(b.title)
      case "updated":
      default:
        return toTime(b.updated_at) - toTime(a.updated_at)
    }
  })
}
