// @retorquere/bibtex-parser ships no type declarations (the dist/types path in
// its package.json doesn't exist), so this declares the subset of its API we
// use. See lib/bibtex.ts for the consumer.
declare module "@retorquere/bibtex-parser" {
  export interface Name {
    firstName?: string
    lastName?: string
    prefix?: string
    suffix?: string
    /** Literal/institutional name in braces, e.g. {ACM}. */
    name?: string
  }

  /** A parsed field is a string, a list of strings, or a list of creators. */
  export type FieldValue = string | string[] | Name[]

  export interface Entry {
    type: string
    key: string
    fields: Record<string, FieldValue | undefined>
    mode: Record<string, string>
    input: string
  }

  export interface ParseError {
    error: string
    [key: string]: unknown
  }

  export interface Bibliography {
    entries: Entry[]
    errors: ParseError[]
    comments: string[]
    strings: Record<string, string>
    preamble: string[]
    jabref: unknown
  }

  export interface ParseOptions {
    /** When false, titles keep their original casing (only braces/LaTeX are resolved). */
    sentenceCase?: boolean
    /** When true, values are returned verbatim (braces and `--` kept). */
    raw?: boolean
  }

  export function parse(input: string, options?: ParseOptions): Bibliography
  export function parseAsync(input: string, options?: ParseOptions): Promise<Bibliography>
}
