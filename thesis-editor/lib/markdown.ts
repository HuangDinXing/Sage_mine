import hljs from "highlight.js"
import { Marked } from "marked"
import { markedHighlight } from "marked-highlight"
import markedKatex from "marked-katex-extension"

import type { SynchronousOptions } from "marked-highlight"

/**
 * Converts a Markdown string to HTML, with custom LaTeX rendering support.
 * @param markdown The Markdown string to convert.
 * @returns A Promise that resolves to the HTML string.
 */
export async function markdownToHtml(markdown: string): Promise<string> {
  if (markdown.trim() === "") {
    return ""
  }

  try {
    const markedInstance = new Marked()

    const katexOptions = {
      throwOnError: true,
    }

    const highlightingOptions: SynchronousOptions = {
      emptyLangClass: "hljs",
      langPrefix: "hljs language-",
      highlight(code, lang, _info) {
        const language = hljs.getLanguage(lang) != null ? lang : "plaintext"
        return hljs.highlight(code, { language }).value
      },
    }

    markedInstance.use(markedKatex(katexOptions), markedHighlight(highlightingOptions))

    return await markedInstance.parse(markdown)
  } catch (error: unknown) {
    console.error("Error processing markdown:", error)

    return `Error processing markdown: ${error instanceof Error ? error.message : String(error)}`
  }
}
