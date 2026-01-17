"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { ApiKeyUpdate, Rule, UserConfigResponse, UserConfigUpdate } from "@/types/user-config"

const BASE_URL = "/user-config"
const API_KEY_URL = "/user-config/api-key"
const USER_CONFIG_QUERY_KEY = ["user-config"]
const RULES_DEFAULT_QUERY_KEY = ["rules", "default"]

export function useUserConfig() {
  const queryClient = useQueryClient()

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

  const {
    data: defaultRules,
    isLoading: isLoadingDefaultRules,
    refetch: refetchDefaultRules,
  } = useQuery({
    queryKey: RULES_DEFAULT_QUERY_KEY,
    queryFn: async () =>
      await sendApiRequest<Rule[]>("/user-config/rules/default", {
        method: "GET",
      }),
  })

  const updateUserConfigMutation = useMutation({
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

  const setApiKeyMutation = useMutation({
    mutationFn: async (data: ApiKeyUpdate) =>
      await sendApiRequest<UserConfigResponse>(
        API_KEY_URL,
        {
          method: "PUT",
          data,
        },
        true
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: USER_CONFIG_QUERY_KEY })
    },
  })

  const deleteApiKeyMutation = useMutation({
    mutationFn: async () =>
      await sendApiRequest<null>(
        API_KEY_URL,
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
    // update user-config
    updateUserConfig: updateUserConfigMutation.mutateAsync,
    isUpdatingUserConfig: updateUserConfigMutation.isPending,
    // custom rules defaults
    defaultRules,
    isLoadingDefaultRules,
    refetchDefaultRules,
    // api key mutations
    setApiKey: setApiKeyMutation.mutateAsync,
    deleteApiKey: deleteApiKeyMutation.mutateAsync,
    isSettingApiKey: setApiKeyMutation.isPending,
    isDeletingApiKey: deleteApiKeyMutation.isPending,
  }
}
