"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import type {
  AffiliationResponse,
  AffiliationUpdateRequest,
} from "@/features/settings/types/affiliation"
import { APIError, sendApiRequest } from "@/lib/api/client"

const BASE_URL = "/users/me/affiliation"
const AFFILIATION_QUERY_KEY = ["affiliation"]
const HTTP_NOT_FOUND = 404

export function useAffiliation() {
  const queryClient = useQueryClient()

  const { data: affiliation, isLoading } = useQuery({
    queryKey: AFFILIATION_QUERY_KEY,
    queryFn: async () => {
      try {
        return await sendApiRequest<AffiliationResponse>(BASE_URL, { method: "GET" })
      } catch (err) {
        if (err instanceof APIError && err.status === HTTP_NOT_FOUND) return null
        throw err
      }
    },
  })

  const upsertMutation = useMutation({
    mutationFn: async (data: AffiliationUpdateRequest) =>
      await sendApiRequest<AffiliationResponse>(BASE_URL, { method: "PUT", data }, true),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: AFFILIATION_QUERY_KEY })
    },
  })

  return {
    affiliation,
    isLoading,
    upsertAffiliation: upsertMutation.mutateAsync,
    isUpserting: upsertMutation.isPending,
  }
}
