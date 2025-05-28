// API 基礎類型定義
export interface ApiResponse<T = unknown> {
  data: T
  message: string | null
}
