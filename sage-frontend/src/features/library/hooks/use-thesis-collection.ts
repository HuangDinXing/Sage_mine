"use client"

import { useState } from "react"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import type { FileUploadProgress } from "@/lib/api/client"
import { sendApiRequest, uploadFileWithProgress } from "@/lib/api/client"
import type { Thesis, ThesisCreate } from "@/types/models"

const BASE_URL = "/theses"
const THESIS_LIST_KEY = ["thesis"]

// Owns the thesis *collection*: the list query plus create / delete / upload.
// Single-thesis editing lives in the editor's useThesisApi; both sides share the
// ["thesis"] query key so cache invalidation stays coordinated without a
// cross-feature import.
export function useThesisCollection() {
  const queryClient = useQueryClient()
  const [uploadProgress, setUploadProgress] = useState<FileUploadProgress | null>(null)

  const {
    data: thesisList,
    isLoading: isListLoading,
    error: listError,
  } = useQuery({
    queryKey: THESIS_LIST_KEY,
    queryFn: async () =>
      await sendApiRequest<Thesis[]>(BASE_URL, {
        method: "GET",
      }),
  })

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
      queryClient.invalidateQueries({ queryKey: THESIS_LIST_KEY })
    },
  })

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
      queryClient.invalidateQueries({ queryKey: THESIS_LIST_KEY })
    },
  })

  const uploadThesisMutation = useMutation({
    mutationFn: async (file: File) =>
      await uploadFileWithProgress<Thesis>(`${BASE_URL}/upload`, file, {
        onProgress: (progress) => {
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
      queryClient.invalidateQueries({ queryKey: THESIS_LIST_KEY })
      setUploadProgress(null)
    },
    onError: () => {
      setUploadProgress(null)
    },
  })

  const deleteThesis = async (id: string): Promise<boolean> => {
    try {
      await deleteThesisMutation.mutateAsync(id)
      return true
    } catch {
      return false
    }
  }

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
    isListLoading,
    listError,

    // Upload progress
    uploadProgress,

    // Create
    createThesisMutation,
    isCreateLoading: createThesisMutation.isPending,
    createError: createThesisMutation.error,

    // Delete
    deleteThesis,
    isDeleteLoading: deleteThesisMutation.isPending,
    deleteError: deleteThesisMutation.error,

    // Upload
    uploadThesis,
    isUploadLoading: uploadThesisMutation.isPending,
    uploadError: uploadThesisMutation.error,
  }
}
