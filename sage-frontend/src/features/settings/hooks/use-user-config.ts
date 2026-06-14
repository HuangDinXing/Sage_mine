"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import type {
  ListModelsRequest,
  ModelInfo,
  Rule,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"
import { sendApiRequest } from "@/lib/api/client"

// Re-exported so settings pages keep a single import site alongside the hook;
// the implementation lives in lib/ to stay unit-testable without the API layer.
export { buildConfigUpdate } from "@/features/settings/lib/user-config"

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
