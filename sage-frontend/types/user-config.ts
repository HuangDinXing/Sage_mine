// User configuration types

export enum Language {
  EN = "en",
  ZH_TW = "zh-TW",
}

export enum ConversionMode {
  DOCLING = "docling",
  MARKER = "marker",
}

export const CONVERSION_MODE_LABELS: Record<ConversionMode, string> = {
  [ConversionMode.DOCLING]: "Docling",
  [ConversionMode.MARKER]: "Marker",
}

export const CONVERSION_MODE_OPTIONS = Object.values(ConversionMode) as ConversionMode[]

export const isConversionMode = (v: unknown): v is ConversionMode =>
  typeof v === "string" && (Object.values(ConversionMode) as string[]).includes(v)

export const LANGUAGE_LABELS: Record<Language, string> = {
  [Language.EN]: "English",
  [Language.ZH_TW]: "繁體中文",
}

export const LANGUAGE_OPTIONS = Object.values(Language) as Language[]

export const isLanguage = (v: unknown): v is Language =>
  typeof v === "string" && (Object.values(Language) as string[]).includes(v)

// LLM Provider types
export enum LLMProvider {
  GOOGLE = "google",
  OPENAI = "openai",
  OLLAMA = "ollama",
}

export const PROVIDER_LABELS: Record<LLMProvider, string> = {
  [LLMProvider.GOOGLE]: "Google",
  [LLMProvider.OPENAI]: "OpenAI",
  [LLMProvider.OLLAMA]: "Ollama",
}

export const PROVIDER_OPTIONS = Object.values(LLMProvider) as LLMProvider[]

export const isLLMProvider = (v: unknown): v is LLMProvider =>
  typeof v === "string" && (Object.values(LLMProvider) as string[]).includes(v)

// Provider config types
interface BaseProviderConfig {
  provider: LLMProvider
  chat_model: string
  embedding_model: string
}

export interface GoogleProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.GOOGLE
  api_key: string
}

export interface OpenAIProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.OPENAI
  api_key: string
}

export interface OllamaProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.OLLAMA
  endpoint: string
}

export type ProviderConfig = GoogleProviderConfig | OpenAIProviderConfig | OllamaProviderConfig

// Helper to check if provider requires API key
export const providerRequiresApiKey = (provider: LLMProvider): boolean =>
  provider === LLMProvider.GOOGLE || provider === LLMProvider.OPENAI

// Model types
export enum ModelType {
  CHAT = "chat",
  EMBEDDING = "embedding",
}

export interface ModelInfo {
  name: string
  type: ModelType
}

// List models request
export interface ListModelsRequest {
  provider: LLMProvider
  api_key?: string
  endpoint?: string
}

export interface Rule {
  name: string
  description: string
  additional?: string | null
}

export interface UserConfig {
  id: string
  user_id: string
  language: Language
  custom_rules?: Rule[]
  provider_config?: ProviderConfig | null
  conversion_mode: ConversionMode
  created_at: string
  updated_at: string
}

export interface UserConfigResponse {
  id: string
  user_id: string
  language: Language
  custom_rules?: Rule[]
  provider_config?: ProviderConfig | null
  conversion_mode: ConversionMode
  created_at: string
  updated_at: string
}

export interface UserConfigUpdate {
  language: Language
  custom_rules?: Rule[]
  provider_config: ProviderConfig
  conversion_mode: ConversionMode
}
