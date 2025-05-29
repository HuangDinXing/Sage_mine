// Authentication types and constants

export interface User {
  id: string // UUID
  username: string
  email: string
  created_at: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  user: User
}
