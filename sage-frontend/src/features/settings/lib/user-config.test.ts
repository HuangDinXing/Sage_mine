import { describe, expect, it } from "vitest"

import { buildConfigUpdate } from "@/features/settings/lib/user-config"
import type {
  ProviderConfig,
  Rule,
  UserConfigResponse,
} from "@/features/settings/types/user-config"
import {
  ConversionMode,
  Language,
  LLMProvider,
  ReviewerMode,
} from "@/features/settings/types/user-config"

const providerConfig: ProviderConfig = {
  provider: LLMProvider.OPENAI,
  api_key: "",
  chat_model_large: "gpt-large",
  chat_model_small: "gpt-small",
}

const customRules: Rule[] = [
  { name: "rule-1", description: "first rule" },
  { name: "rule-2", description: "second rule", additional: "extra" },
]

const baseConfig: UserConfigResponse = {
  id: "config-1",
  user_id: "user-1",
  language: Language.EN,
  conversion_mode: ConversionMode.DOCLING,
  reviewer_mode: ReviewerMode.STABLE,
  custom_rules: customRules,
  provider_config: providerConfig,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
}

describe("buildConfigUpdate", () => {
  it("returns null when provider_config is missing, since the backend rejects such updates", () => {
    expect(buildConfigUpdate({ ...baseConfig, provider_config: null }, {})).toBeNull()
    expect(buildConfigUpdate({ ...baseConfig, provider_config: undefined }, {})).toBeNull()
  })

  it("echoes the full current config so a partial save never wipes other fields", () => {
    const update = buildConfigUpdate(baseConfig, { language: Language.ZH_TW })

    expect(update).toEqual({
      language: Language.ZH_TW,
      conversion_mode: ConversionMode.DOCLING,
      reviewer_mode: ReviewerMode.STABLE,
      custom_rules: customRules,
      provider_config: providerConfig,
    })
  })

  it("sends an empty array instead of omitting custom_rules, which would wipe stored rules", () => {
    const update = buildConfigUpdate({ ...baseConfig, custom_rules: undefined }, {})

    expect(update?.custom_rules).toEqual([])
  })

  it("lets the partial override any echoed field", () => {
    const newRules: Rule[] = [{ name: "rule-3", description: "replacement" }]
    const newProvider: ProviderConfig = {
      provider: LLMProvider.OLLAMA,
      endpoint: "http://localhost:11434",
      chat_model_large: "llama-large",
      chat_model_small: "llama-small",
    }

    const update = buildConfigUpdate(baseConfig, {
      conversion_mode: ConversionMode.MARKER,
      custom_rules: newRules,
      provider_config: newProvider,
    })

    expect(update).toEqual({
      language: Language.EN,
      conversion_mode: ConversionMode.MARKER,
      reviewer_mode: ReviewerMode.STABLE,
      custom_rules: newRules,
      provider_config: newProvider,
    })
  })

  it("echoes the masked api_key untouched — the backend keeps the stored key for an empty string", () => {
    const update = buildConfigUpdate(baseConfig, { language: Language.ZH_TW })

    expect(update?.provider_config).toBe(providerConfig)
    expect(
      update?.provider_config != null && "api_key" in update.provider_config
        ? update.provider_config.api_key
        : undefined
    ).toBe("")
  })
})
