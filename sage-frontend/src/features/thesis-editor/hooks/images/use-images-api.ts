"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { useThesisId } from "@/features/thesis-editor/hooks/thesis/use-thesis-id"
import type { Image, ImageCreate, ImageUpdate } from "@/features/thesis-editor/types/image"
import { sendApiRequest } from "@/lib/api/client"

const BASE_URL = "/images"

export const useImagesApi = () => {
  const thesisId = useThesisId()

  const queryClient = useQueryClient()

  const {
    data: images,
    isLoading: isListLoading,
    error: listError,
  } = useQuery({
    queryKey: ["images", thesisId],
    queryFn: async () =>
      await sendApiRequest<Image[]>(`${BASE_URL}/thesis/${thesisId}`, {
        method: "GET",
      }),
    enabled: Boolean(thesisId),
  })

  const useGetImage = (id: string) =>
    useQuery({
      queryKey: ["images", "detail", id],
      queryFn: async () =>
        await sendApiRequest<Image>(`${BASE_URL}/${id}`, {
          method: "GET",
        }),
      enabled: Boolean(id),
    })

  const createImageMutation = useMutation({
    mutationFn: async (imageData: ImageCreate) => {
      const formData = new FormData()
      formData.append("file", imageData.file)
      formData.append("alt", imageData.alt)
      formData.append("thesis_id", imageData.thesis_id)

      return await sendApiRequest<Image>(
        BASE_URL,
        {
          method: "POST",
          data: formData,
        },
        true
      )
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["images", thesisId] })
    },
  })

  const updateImageMutation = useMutation({
    mutationFn: async ({ id, ...imageData }: ImageUpdate & { id: string }) =>
      await sendApiRequest<Image>(
        `${BASE_URL}/${id}`,
        {
          method: "PUT",
          data: imageData,
        },
        true
      ),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["images", "detail", data.id] })
      queryClient.invalidateQueries({ queryKey: ["images", thesisId] })
    },
  })

  const deleteImageMutation = useMutation({
    mutationFn: async (id: string) =>
      await sendApiRequest<null>(
        `${BASE_URL}/${id}`,
        {
          method: "DELETE",
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["images", thesisId] })
    },
  })

  const createImage = async (imageData: ImageCreate): Promise<boolean> => {
    try {
      await createImageMutation.mutateAsync(imageData)
      return true
    } catch {
      return false
    }
  }

  const updateImage = async (id: string, imageData: ImageUpdate): Promise<boolean> => {
    try {
      await updateImageMutation.mutateAsync({ id, ...imageData })
      return true
    } catch {
      return false
    }
  }

  const deleteImage = async (id: string): Promise<boolean> => {
    try {
      await deleteImageMutation.mutateAsync(id)
      return true
    } catch {
      return false
    }
  }

  const isLoading =
    isListLoading ||
    createImageMutation.isPending ||
    updateImageMutation.isPending ||
    deleteImageMutation.isPending

  return {
    images,
    useGetImage,
    isListLoading,
    isLoading,
    isCreateLoading: createImageMutation.isPending,
    isUpdateLoading: updateImageMutation.isPending,
    isDeleteLoading: deleteImageMutation.isPending,
    createImage,
    updateImage,
    deleteImage,
    listError,
    createError: createImageMutation.error,
    updateError: updateImageMutation.error,
    deleteError: deleteImageMutation.error,
    createImageMutation,
    updateImageMutation,
    deleteImageMutation,
  }
}
