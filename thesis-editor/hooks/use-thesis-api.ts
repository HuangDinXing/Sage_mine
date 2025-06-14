"use client"

import { sendApiRequest } from "@/lib/api/client"
import type { Thesis, ThesisCreate, ThesisUpdate } from "@/types/models"
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

const BASE_URL = "/theses"

export function useThesisApi() {
  const queryClient = useQueryClient()

  // Query for all thesis
  const {
    data: thesisList,
    isLoading: isListLoading,
    error: listError,
  } = useQuery({
    queryKey: ["thesis"],
    queryFn: async () => {
      return await sendApiRequest<Thesis[]>(BASE_URL, {
        method: "GET",
      })
    },
  })

  // Query for single thesis
  const getThesis = (id: string) => {
    return useQuery({
      queryKey: ["thesis", id],
      queryFn: async () => {
        return await sendApiRequest<Thesis>(`${BASE_URL}/${id}`, {
          method: "GET",
        })
      },
      enabled: Boolean(id),
    })
  }

  // Create thesis mutation
  const createThesisMutation = useMutation({
    mutationFn: async (thesisData: ThesisCreate) => {
      return await sendApiRequest<Thesis>(BASE_URL, {
        method: "POST",
        data: thesisData,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  // Update thesis mutation
  const updateThesisMutation = useMutation({
    mutationFn: async ({ id, ...thesisData }: ThesisUpdate & { id: string }) => {
      return await sendApiRequest<Thesis>(`${BASE_URL}/${id}`, {
        method: "PUT",
        data: thesisData,
      })
    },
    onSuccess: data => {
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
      queryClient.invalidateQueries({ queryKey: ["thesis", data.id] })
    },
  })

  // Delete thesis mutation
  const deleteThesisMutation = useMutation({
    mutationFn: async (id: string) => {
      return await sendApiRequest<null>(`${BASE_URL}/${id}`, {
        method: "DELETE",
      })
    },
    onSuccess: () => {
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

  const deleteThesis = async (id: string): Promise<boolean> => {
    try {
      await deleteThesisMutation.mutateAsync(id)
      return true
    } catch {
      return false
    }
  }

  return {
    // Data
    thesisList,
    getThesis,

    // Loading states
    isListLoading,
    isLoading:
      isListLoading ||
      createThesisMutation.isPending ||
      updateThesisMutation.isPending ||
      deleteThesisMutation.isPending,

    // Granular loading states
    isCreateLoading: createThesisMutation.isPending,
    isUpdateLoading: updateThesisMutation.isPending,
    isDeleteLoading: deleteThesisMutation.isPending,

    // Methods
    createThesis,
    updateThesis,
    deleteThesis,

    // Error states
    listError,
    createError: createThesisMutation.error,
    updateError: updateThesisMutation.error,
    deleteError: deleteThesisMutation.error,

    // Raw mutations (for advanced usage)
    createThesisMutation,
    updateThesisMutation,
    deleteThesisMutation,
  }
}
