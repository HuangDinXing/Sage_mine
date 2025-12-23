// User configuration types

export type Language = "en" | "zh-TW"

export interface UserConfig {
  id: string
  user_id: string
  has_api_key: boolean
  language: Language
  created_at: string
  updated_at: string
}

export interface UserConfigResponse {
  id: string
  user_id: string
  has_api_key: boolean
  language: Language
  created_at: string
  updated_at: string
}

export interface UserConfigUpdate {
  language: Language
}

export interface ApiKeyUpdate {
  api_key: string
}
