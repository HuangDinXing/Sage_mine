"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { UserConfigResponse, UserConfigUpdate } from "@/types/user-config"

const BASE_URL = "/user-config"
const USER_CONFIG_QUERY_KEY = ["user-config"]

export function useUserConfig() {
  const queryClient = useQueryClient()

  // Query for user config
  const {
    data: userConfig,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: USER_CONFIG_QUERY_KEY,
    queryFn: async () =>
      await sendApiRequest<UserConfigResponse>(BASE_URL, {
        method: "GET",
      }),
  })

  // Update user config mutation
  const updateConfigMutation = useMutation({
    mutationFn: async (configData: UserConfigUpdate) =>
      await sendApiRequest<UserConfigResponse>(
        BASE_URL,
        {
          method: "PUT",
          data: configData,
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USER_CONFIG_QUERY_KEY })
    },
  })

  // Delete user config mutation
  const deleteConfigMutation = useMutation({
    mutationFn: async () =>
      await sendApiRequest<null>(
        BASE_URL,
        {
          method: "DELETE",
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USER_CONFIG_QUERY_KEY })
    },
  })

  return {
    userConfig,
    isLoading,
    error,
    refetch,
    updateConfig: updateConfigMutation.mutateAsync,
    deleteConfig: deleteConfigMutation.mutateAsync,
    isUpdating: updateConfigMutation.isPending,
    isDeleting: deleteConfigMutation.isPending,
  }
}
