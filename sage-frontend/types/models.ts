// Domain model types for thesis management

import type { AnalysisTaskResult } from "./analysis"

// Author related interfaces
export interface AuthorBase {
  name: string
  email?: string
}

export type AuthorCreate = AuthorBase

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

export type KeywordCreate = KeywordBase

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

export type ReferenceCreate = ReferenceBase

export interface Reference extends ReferenceBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Thesis Settings related interfaces
export interface ThesisSettingsBase {
  template_name: string
  csl_style: string
  language: string
}

export type ThesisSettingsCreate = ThesisSettingsBase

export type ThesisSettingsUpdate = ThesisSettingsBase

export interface ThesisSettings extends ThesisSettingsBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Thesis Metadata related interfaces
export interface ThesisMetadataBase {
  advisor: string
  doi: string
  defense_year: string
  defense_month: string
  defense_day: string
}

export type ThesisMetadataUpdate = ThesisMetadataBase

export interface ThesisMetadata extends ThesisMetadataBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
}

// Thesis related interfaces
export interface ThesisBase {
  title: string
  content: string
  abstract: string
  acknowledgement: string
}

export interface ThesisCreate extends ThesisBase {
  authors: AuthorCreate[]
  keywords: KeywordCreate[]
  references: ReferenceCreate[]
}

export interface ThesisUpdate {
  title?: string
  content?: string
  abstract?: string
  acknowledgement?: string
  authors?: Author[]
  keywords?: Keyword[]
  references?: Reference[]
}

export interface Thesis extends ThesisBase {
  id: string
  pdf_path?: string
  created_at?: Date
  updated_at?: Date
  authors: Author[]
  keywords: Keyword[]
  references: Reference[]
  thesis_settings: ThesisSettings
  thesis_metadata?: ThesisMetadata
  conversations: Conversation[]
  analysis_task?: AnalysisTaskResult
}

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

// Conversation related interfaces
export interface Message {
  type: string
  content: string
}

export interface Conversation {
  id: string
  name: string
  created_at?: Date
  updated_at?: Date
}

export interface ConversationCreate {
  name: string
  thesis_id: string
}

export interface ConversationUpdate {
  name: string
}

export interface ChatRequest {
  message: string
  thesis_id: string
}

export interface ChatResponse {
  answer: string
  conversation: Conversation
}
