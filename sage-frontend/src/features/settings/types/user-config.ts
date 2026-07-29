export enum Language {
  EN = "en",
  ZH_TW = "zh-TW",
}

export enum ConversionMode {
  DOCLING = "docling",
  MARKER = "marker",
  // MinerU quality presets, low to high hardware tier.
  MINERU_PIPELINE = "mineru-pipeline",
  MINERU_VLM = "mineru-vlm",
  MINERU_VLM_HIGH = "mineru-vlm-high",
}

export const CONVERSION_MODE_LABELS: Record<ConversionMode, string> = {
  [ConversionMode.DOCLING]: "Docling",
  [ConversionMode.MARKER]: "Marker",
  [ConversionMode.MINERU_PIPELINE]: "MinerU Pipeline",
  [ConversionMode.MINERU_VLM]: "MinerU VLM",
  [ConversionMode.MINERU_VLM_HIGH]: "MinerU VLM High",
}

// Display order: conversion accuracy, best first
// (OmniDocBench: MinerU VLM high > VLM > pipeline > Marker > Docling).
export const CONVERSION_MODE_OPTIONS: ConversionMode[] = [
  ConversionMode.MINERU_VLM_HIGH,
  ConversionMode.MINERU_VLM,
  ConversionMode.MINERU_PIPELINE,
  ConversionMode.MARKER,
  ConversionMode.DOCLING,
]

export const isConversionMode = (v: unknown): v is ConversionMode =>
  typeof v === "string" && (Object.values(ConversionMode) as string[]).includes(v)

export enum ReviewerMode {
  // exp is an experimental reviewer variant whose internals change over time;
  // the frontend only distinguishes stable vs experimental.
  STABLE = "stable",
  EXP = "exp",
}

export const REVIEWER_MODE_LABELS: Record<ReviewerMode, string> = {
  [ReviewerMode.STABLE]: "Stable",
  [ReviewerMode.EXP]: "Exp",
}

export const REVIEWER_MODE_OPTIONS: ReviewerMode[] = [ReviewerMode.STABLE, ReviewerMode.EXP]

export const isReviewerMode = (v: unknown): v is ReviewerMode =>
  typeof v === "string" && (Object.values(ReviewerMode) as string[]).includes(v)

export const LANGUAGE_LABELS: Record<Language, string> = {
  [Language.EN]: "English",
  [Language.ZH_TW]: "繁體中文",
}

export const LANGUAGE_OPTIONS = Object.values(Language) as Language[]

export const isLanguage = (v: unknown): v is Language =>
  typeof v === "string" && (Object.values(Language) as string[]).includes(v)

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

interface BaseProviderConfig {
  provider: LLMProvider
  chat_model_large: string
  chat_model_small: string
}

interface GoogleProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.GOOGLE
  api_key: string
}

interface OpenAIProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.OPENAI
  api_key: string
}

interface OllamaProviderConfig extends BaseProviderConfig {
  provider: LLMProvider.OLLAMA
  endpoint: string
}

export type ProviderConfig = GoogleProviderConfig | OpenAIProviderConfig | OllamaProviderConfig

export const providerRequiresApiKey = (provider: LLMProvider): boolean =>
  provider === LLMProvider.GOOGLE || provider === LLMProvider.OPENAI

export enum ModelType {
  CHAT = "chat",
}

// Mirrors backend schemas/provider/provider.py ModelCapabilities.
// null/undefined means unknown (no registry entry for the model).
export interface ModelCapabilities {
  supports_vision?: boolean | null
  supports_tools?: boolean | null
  supports_reasoning?: boolean | null
  context_window?: number | null
  max_output_tokens?: number | null
}

export interface ModelInfo {
  name: string
  type: ModelType
  capabilities?: ModelCapabilities | null
}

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

export interface UserConfigResponse {
  id: string
  user_id: string
  language: Language
  custom_rules?: Rule[] | null
  provider_config?: ProviderConfig | null
  conversion_mode: ConversionMode
  reviewer_mode: ReviewerMode
  created_at: string
  updated_at: string
}

export interface UserConfigUpdate {
  language: Language
  custom_rules?: Rule[]
  provider_config: ProviderConfig
  conversion_mode: ConversionMode
  reviewer_mode: ReviewerMode
}
