// User configuration types

export interface UserConfig {
  id: string
  user_id: string
  has_api_key: boolean
  created_at: string
  updated_at: string
}

export interface UserConfigResponse {
  id: string
  user_id: string
  has_api_key: boolean
  created_at: string
  updated_at: string
}

export interface UserConfigUpdate {
  api_key: string
}
