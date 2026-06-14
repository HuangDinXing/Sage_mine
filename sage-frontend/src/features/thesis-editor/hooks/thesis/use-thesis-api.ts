"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { API_CONFIG, sendApiRequest } from "@/lib/api/client"
import { useAuthStore } from "@/store/auth-store"
import type {
  Thesis,
  ThesisMetadataUpdate,
  ThesisSettingsUpdate,
  ThesisUpdate,
} from "@/types/thesis"

const BASE_URL = "/theses"

const triggerFileDownload = (blob: Blob): void => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

// Single-thesis editing surface for the editor. The thesis *collection* (list
// query, create / delete / upload) lives in library's useThesisCollection; both
// sides share the ["thesis"] query key so cache invalidation stays coordinated.
export function useThesisApi() {
  const queryClient = useQueryClient()

  // Query for single thesis. This cache entry is the single source of truth
  // for the editor, so we disable background refetches that would clobber the
  // user's unsaved edits; it is refreshed only via explicit cache writes after
  // a save (see hooks/use-thesis and the mutations below).
  const useGetThesis = (id: string) =>
    useQuery({
      queryKey: ["thesis", id],
      queryFn: async () =>
        await sendApiRequest<Thesis>(`${BASE_URL}/${id}`, {
          method: "GET",
        }),
      enabled: Boolean(id),
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      refetchOnReconnect: false,
    })

  // Update thesis mutation. The editor save flow owns the single-thesis cache
  // entry (it writes formatted content back itself, guarding against clobbering
  // in-flight edits), so here we only refresh the list query.
  const updateThesisMutation = useMutation({
    mutationFn: async ({ id, ...thesisData }: ThesisUpdate & { id: string }) =>
      await sendApiRequest<Thesis>(
        `${BASE_URL}/${id}`,
        {
          method: "PUT",
          data: thesisData,
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["thesis"], exact: true })
    },
  })

  const downloadDocx = async (id: string): Promise<boolean> => {
    try {
      const { token } = useAuthStore.getState()
      const headers: Record<string, string> = {}

      if (token != null && token.trim() !== "") {
        headers.Authorization = `Bearer ${token}`
      }

      const response = await fetch(`${API_CONFIG.baseUrl}/theses/${id}/download-docx/`, {
        method: "GET",
        headers,
      })

      if (!response.ok) {
        return false
      }

      const blob = await response.blob()
      triggerFileDownload(blob)
      return true
    } catch {
      return false
    }
  }

  // Update thesis settings mutation. Patch the cached thesis in place rather
  // than invalidating the single-thesis query, so any unsaved editor content
  // survives; the list query is refreshed for the home page.
  const updateThesisSettingsMutation = useMutation({
    mutationFn: async ({ id, settingsData }: { id: string; settingsData: ThesisSettingsUpdate }) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${id}/settings/`,
        {
          method: "PUT",
          data: settingsData,
        },
        true
      ),
    onSuccess: (_, { id, settingsData }) => {
      queryClient.setQueryData<Thesis>(["thesis", id], (old) =>
        old == null ? old : { ...old, thesis_settings: { ...old.thesis_settings, ...settingsData } }
      )
      queryClient.invalidateQueries({ queryKey: ["thesis"], exact: true })
    },
  })

  // Update thesis metadata mutation (same in-place patch strategy as settings).
  const updateThesisMetadataMutation = useMutation({
    mutationFn: async ({ id, metadataData }: { id: string; metadataData: ThesisMetadataUpdate }) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${id}/metadata/`,
        {
          method: "PUT",
          data: metadataData,
        },
        true
      ),
    onSuccess: (_, { id, metadataData }) => {
      queryClient.setQueryData<Thesis>(["thesis", id], (old) => {
        if (old?.thesis_metadata == null) return old
        return { ...old, thesis_metadata: { ...old.thesis_metadata, ...metadataData } }
      })
      queryClient.invalidateQueries({ queryKey: ["thesis"], exact: true })
    },
  })

  // Generate PDF mutation
  const generatePdfMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<Thesis>(
        `${BASE_URL}/${thesisId}/generate-pdf`,
        {
          method: "POST",
        },
        true
      ),
    retry: false,
    onSuccess: (data) => {
      // Only the PDF path changed server-side; patch it in to avoid discarding
      // unsaved editor content that a full refetch would overwrite.
      queryClient.setQueryData<Thesis>(["thesis", data.id], (old) =>
        old == null ? old : { ...old, pdf_path: data.pdf_path }
      )
      queryClient.invalidateQueries({ queryKey: ["thesis"], exact: true })
    },
  })

  const updateThesis = async (id: string, thesisData: ThesisUpdate): Promise<boolean> => {
    try {
      await updateThesisMutation.mutateAsync({ id, ...thesisData })
      return true
    } catch {
      return false
    }
  }

  const updateThesisSettings = async (
    id: string,
    settingsData: ThesisSettingsUpdate
  ): Promise<boolean> => {
    try {
      await updateThesisSettingsMutation.mutateAsync({ id, settingsData })
      return true
    } catch {
      return false
    }
  }

  const updateThesisMetadata = async (
    id: string,
    metadataData: ThesisMetadataUpdate
  ): Promise<boolean> => {
    try {
      await updateThesisMetadataMutation.mutateAsync({ id, metadataData })
      return true
    } catch {
      return false
    }
  }

  const generatePdf = async (thesisId: string): Promise<boolean> => {
    try {
      await generatePdfMutation.mutateAsync(thesisId)
      return true
    } catch {
      return false
    }
  }

  return {
    // Data
    useGetThesis,

    // Loading states
    isLoading:
      updateThesisMutation.isPending ||
      updateThesisSettingsMutation.isPending ||
      updateThesisMetadataMutation.isPending ||
      generatePdfMutation.isPending,

    // Granular loading states
    isUpdateLoading: updateThesisMutation.isPending,
    isUpdateSettingsLoading: updateThesisSettingsMutation.isPending,
    isUpdateMetadataLoading: updateThesisMetadataMutation.isPending,
    isGeneratePdfLoading: generatePdfMutation.isPending,

    // Methods
    updateThesis,
    downloadDocx,
    updateThesisSettings,
    updateThesisMetadata,
    generatePdf,

    // Error states
    updateError: updateThesisMutation.error,
    updateSettingsError: updateThesisSettingsMutation.error,
    updateMetadataError: updateThesisMetadataMutation.error,
    generatePdfError: generatePdfMutation.error,

    // Raw mutations (for advanced usage)
    updateThesisMutation,
    updateThesisSettingsMutation,
    updateThesisMetadataMutation,
    generatePdfMutation,
  }
}
