// Image API types — only used within the thesis-editor feature

export interface Image {
  id: string
  url: string
  alt: string
  created_at?: Date
  updated_at?: Date
}

export interface ImageCreate {
  file: File
  alt: string
  thesis_id: string
}

export interface ImageUpdate {
  alt: string
}
