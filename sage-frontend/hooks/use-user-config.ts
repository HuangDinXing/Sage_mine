"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type {
  ListModelsRequest,
  ModelInfo,
  Rule,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/types/user-config"

// The backend PUT /user-config replaces the whole resource: language and
// provider_config are required, and an omitted custom_rules wipes stored rules.
// Every partial save must echo the full current config merged with the change.
// Echoing the masked api_key ("") is safe — the backend keeps the stored key.
export function buildConfigUpdate(
  current: UserConfigResponse,
  partial: Partial<UserConfigUpdate>
): UserConfigUpdate | null {
  if (current.provider_config == null) {
    return null
  }
  return {
    language: current.language,
    conversion_mode: current.conversion_mode,
    custom_rules: current.custom_rules ?? [],
    provider_config: current.provider_config,
    ...partial,
  }
}

const BASE_URL = "/user-config"
const MODELS_URL = "/models/list"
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

  const listModelsMutation = useMutation({
    mutationFn: async (request: ListModelsRequest) =>
      await sendApiRequest<ModelInfo[]>(MODELS_URL, {
        method: "POST",
        data: request,
      }),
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
    // list models
    listModels: listModelsMutation.mutateAsync,
    isListingModels: listModelsMutation.isPending,
    listModelsError: listModelsMutation.error,
    resetListModelsError: listModelsMutation.reset,
  }
}
