import type { UserConfigResponse, UserConfigUpdate } from "@/features/settings/types/user-config"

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
    reviewer_mode: current.reviewer_mode,
    custom_rules: current.custom_rules ?? [],
    provider_config: current.provider_config,
    ...partial,
  }
}
