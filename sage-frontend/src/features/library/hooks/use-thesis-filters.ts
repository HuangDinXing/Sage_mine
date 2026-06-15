"use client"

import { parseAsString, parseAsStringLiteral, useQueryStates } from "nuqs"

import { THESIS_SORT_OPTIONS, THESIS_STATUS_FILTERS } from "@/features/library/lib/thesis-filters"

export function useThesisFilters() {
  const [filters, setFilters] = useQueryStates({
    q: parseAsString.withDefault(""),
    status: parseAsStringLiteral(THESIS_STATUS_FILTERS).withDefault("all"),
    sort: parseAsStringLiteral(THESIS_SORT_OPTIONS).withDefault("updated"),
  })

  const hasActiveFilters = filters.q.trim() !== "" || filters.status !== "all"

  const clearFilters = async () => await setFilters({ q: "", status: "all" })

  return { filters, setFilters, hasActiveFilters, clearFilters }
}
