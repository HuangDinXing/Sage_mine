// Domain model types for thesis management

// Author related interfaces
export interface AuthorBase {
  name: string
  email?: string
}

export interface AuthorCreate extends AuthorBase {}

export interface Author extends AuthorBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Keyword related interfaces
export interface KeywordBase {
  name: string
}

export interface KeywordCreate extends KeywordBase {}

export interface Keyword extends KeywordBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Reference related interfaces
export interface ReferenceBase {
  entry_type: string
  cite_key: string
  title?: string
  author?: string
  year?: number
  journal?: string
  volume?: string
  number?: string
  pages?: string
  publisher?: string
  booktitle?: string
  url?: string
  note?: string
}

export interface ReferenceCreate extends ReferenceBase {}

export interface Reference extends ReferenceBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Thesis related interfaces
export interface ThesisBase {
  title: string
  content?: string
}

export interface ThesisCreate extends ThesisBase {
  authors: AuthorCreate[]
  keywords: KeywordCreate[]
  references: ReferenceCreate[]
}

export interface ThesisUpdate {
  title?: string
  content?: string
  authors?: AuthorCreate[]
  keywords?: KeywordCreate[]
  references?: ReferenceCreate[]
}

export interface Thesis extends ThesisBase {
  id: string
  created_at?: Date
  updated_at?: Date
  authors: Author[]
  keywords: Keyword[]
  references: Reference[]
}

// Image related interfaces
export type ImageType = "upload" | "url" | "ai"

export interface Image {
  id: string
  src: string
  alt: string
  type: ImageType
  timestamp: Date
}
