import type { ModelInfo } from "@/features/settings/types/user-config"

// Both model slots run agents that read thesis images, so every selectable
// model must support vision, and must not be known to lack tool calling
// (the reviewer agent cannot run without tools). Unknown capabilities are
// treated as unsupported: the backend registry matches by model family, so
// legitimate chat models are covered even before the registry learns about
// a new version.
export const filterSupportedModels = (models: ModelInfo[]): ModelInfo[] =>
  models.filter(
    (m) => m.capabilities?.supports_vision === true && m.capabilities.supports_tools !== false
  )
