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

// Thesis related interfaces
export interface ThesisBase {
  title: string
  content: string
}

export interface ThesisCreate extends ThesisBase {
  authors: AuthorCreate[]
  keywords: KeywordCreate[]
  references: ReferenceCreate[]
}

export interface ThesisUpdate {
  title?: string
  content?: string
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
  format_settings: ThesisFormat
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

// Thesis Format related interfaces
export interface ThesisFormatBase {
  template_name: string
  csl_style: string
  figure_caption_prefix: string
  table_caption_prefix: string
  equation_prefix: string
}

export type ThesisFormatCreate = ThesisFormatBase

export type ThesisFormatUpdate = ThesisFormatBase

export interface ThesisFormat extends ThesisFormatBase {
  id: string
  thesis_id: string
  created_at?: Date
  updated_at?: Date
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
