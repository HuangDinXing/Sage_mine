// Domain model types for thesis management
export interface Author {
  id: string
  name: string
  email: string
}

export interface Reference {
  id: string
  citation: string
}

export interface Keyword {
  id: string
  value: string
}

export type ImageType = "upload" | "url" | "ai"

export interface Image {
  id: string
  src: string
  alt: string
  type: ImageType
  timestamp: Date
}

export interface Thesis {
  id: string
  title: string
  content: string
  authors: Author[]
  keywords: Keyword[]
  references: Reference[]
  lastModified: Date
  createdAt: Date
}
