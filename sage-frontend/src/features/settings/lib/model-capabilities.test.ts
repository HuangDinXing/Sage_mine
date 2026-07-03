import { describe, expect, it } from "vitest"

import { filterSupportedModels } from "@/features/settings/lib/model-capabilities"
import type { ModelCapabilities, ModelInfo } from "@/features/settings/types/user-config"
import { ModelType } from "@/features/settings/types/user-config"

const model = (name: string, capabilities?: ModelCapabilities | null): ModelInfo => ({
  name,
  type: ModelType.CHAT,
  capabilities,
})

describe("filterSupportedModels", () => {
  it("keeps vision models with tool support", () => {
    const models = [model("gemini-2.5-flash", { supports_vision: true, supports_tools: true })]

    expect(filterSupportedModels(models)).toHaveLength(1)
  })

  it("drops models without vision", () => {
    const models = [model("o3-mini", { supports_vision: false, supports_tools: true })]

    expect(filterSupportedModels(models)).toHaveLength(0)
  })

  it("drops models with unknown capabilities", () => {
    const unknownModel = "mystery-model"

    expect(filterSupportedModels([model(unknownModel, null)])).toHaveLength(0)
    expect(filterSupportedModels([model(unknownModel)])).toHaveLength(0)
    expect(filterSupportedModels([model(unknownModel, {})])).toHaveLength(0)
  })

  it("drops vision models known to lack tool calling", () => {
    const models = [model("chatgpt-4o-latest", { supports_vision: true, supports_tools: false })]

    expect(filterSupportedModels(models)).toHaveLength(0)
  })

  it("keeps vision models whose tool support is unknown", () => {
    const models = [model("llava:13b", { supports_vision: true, supports_tools: null })]

    expect(filterSupportedModels(models)).toHaveLength(1)
  })
})
