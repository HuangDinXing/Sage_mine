"use client"

import { useState } from "react"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import type { FileUploadProgress } from "@/lib/api/client"
import { API_CONFIG, sendApiRequest, uploadFileWithProgress } from "@/lib/api/client"
import { useAuthStore } from "@/store/auth-store"
import type { Thesis, ThesisCreate, ThesisFormatUpdate, ThesisUpdate } from "@/types/models"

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

export function useThesisApi() {
  const queryClient = useQueryClient()

  // Upload progress state
  const [uploadProgress, setUploadProgress] = useState<FileUploadProgress | null>(null)

  // Query for all thesis
  const {
    data: thesisList,
    isLoading: isListLoading,
    error: listError,
  } = useQuery({
    queryKey: ["thesis"],
    queryFn: async () =>
      await sendApiRequest<Thesis[]>(BASE_URL, {
        method: "GET",
      }),
  })

  // Query for single thesis
  const useGetThesis = (id: string) =>
    useQuery({
      queryKey: ["thesis", id],
      queryFn: async () =>
        await sendApiRequest<Thesis>(`${BASE_URL}/${id}`, {
          method: "GET",
        }),
      enabled: Boolean(id),
    })

  // Create thesis mutation
  const createThesisMutation = useMutation({
    mutationFn: async (thesisData: ThesisCreate) =>
      await sendApiRequest<Thesis>(
        BASE_URL,
        {
          method: "POST",
          data: thesisData,
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  // Update thesis mutation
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
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ["thesis", data.id] })
    },
  })

  // Delete thesis mutation
  const deleteThesisMutation = useMutation({
    mutationFn: async (id: string) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${id}`,
        {
          method: "DELETE",
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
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

  // Update thesis format mutation
  const updateThesisFormatMutation = useMutation({
    mutationFn: async ({ id, formatData }: { id: string; formatData: ThesisFormatUpdate }) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${id}/format`,
        {
          method: "PUT",
          data: formatData,
        },
        true
      ),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ["thesis", id] })
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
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
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ["thesis", data.id] })
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  // Helper methods
  const createThesis = async (thesisData: ThesisCreate): Promise<boolean> => {
    try {
      await createThesisMutation.mutateAsync(thesisData)
      return true
    } catch {
      return false
    }
  }

  const updateThesis = async (id: string, thesisData: ThesisUpdate): Promise<boolean> => {
    try {
      await updateThesisMutation.mutateAsync({ id, ...thesisData })
      return true
    } catch {
      return false
    }
  }

  const updateThesisFormat = async (
    id: string,
    formatData: ThesisFormatUpdate
  ): Promise<boolean> => {
    try {
      await updateThesisFormatMutation.mutateAsync({ id, formatData })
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

  const deleteThesis = async (id: string): Promise<boolean> => {
    try {
      await deleteThesisMutation.mutateAsync(id)
      return true
    } catch {
      return false
    }
  }

  // Upload thesis mutation with progress tracking
  const uploadThesisMutation = useMutation({
    mutationFn: async (file: File) =>
      await uploadFileWithProgress<Thesis>(`${BASE_URL}/upload`, file, {
        onProgress: progress => {
          setUploadProgress(progress)
        },
        onSuccess: () => {
          setUploadProgress(null)
        },
        onError: () => {
          setUploadProgress(null)
        },
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
      setUploadProgress(null)
    },
    onError: () => {
      setUploadProgress(null)
    },
  })

  const uploadThesis = async (file: File): Promise<boolean> => {
    try {
      await uploadThesisMutation.mutateAsync(file)
      return true
    } catch {
      return false
    }
  }

  return {
    // Data
    thesisList,
    useGetThesis,

    // Upload progress
    uploadProgress,

    // Loading states
    isListLoading,
    isLoading:
      isListLoading ||
      createThesisMutation.isPending ||
      updateThesisMutation.isPending ||
      deleteThesisMutation.isPending ||
      updateThesisFormatMutation.isPending ||
      uploadThesisMutation.isPending ||
      generatePdfMutation.isPending,

    // Granular loading states
    isCreateLoading: createThesisMutation.isPending,
    isUpdateLoading: updateThesisMutation.isPending,
    isDeleteLoading: deleteThesisMutation.isPending,
    isUpdateFormatLoading: updateThesisFormatMutation.isPending,
    isUploadLoading: uploadThesisMutation.isPending,
    isGeneratePdfLoading: generatePdfMutation.isPending,

    // Methods
    createThesis,
    updateThesis,
    deleteThesis,
    uploadThesis,
    downloadDocx,
    updateThesisFormat,
    generatePdf,

    // Error states
    listError,
    createError: createThesisMutation.error,
    updateError: updateThesisMutation.error,
    deleteError: deleteThesisMutation.error,
    updateFormatError: updateThesisFormatMutation.error,
    uploadError: uploadThesisMutation.error,
    generatePdfError: generatePdfMutation.error,

    // Raw mutations (for advanced usage)
    createThesisMutation,
    updateThesisMutation,
    deleteThesisMutation,
    updateThesisFormatMutation,
    uploadThesisMutation,
    generatePdfMutation,
  }
}
