// User configuration types

export enum Language {
  EN = "en",
  ZH_TW = "zh-TW",
}

export const LANGUAGE_LABELS: Record<Language, string> = {
  [Language.EN]: "English",
  [Language.ZH_TW]: "繁體中文",
}

export const LANGUAGE_OPTIONS = Object.values(Language) as Language[]

export const isLanguage = (v: unknown): v is Language =>
  typeof v === "string" && (Object.values(Language) as string[]).includes(v)

export interface Rule {
  name: string
  description: string
  additional?: string | null
}

export interface UserConfig {
  id: string
  user_id: string
  has_api_key: boolean
  language: Language
  custom_rules?: Rule[]
  created_at: string
  updated_at: string
}

export interface UserConfigResponse {
  id: string
  user_id: string
  has_api_key: boolean
  language: Language
  custom_rules?: Rule[]
  created_at: string
  updated_at: string
}

export interface UserConfigUpdate {
  language: Language
  custom_rules?: Rule[]
}

export interface ApiKeyUpdate {
  api_key: string
}
