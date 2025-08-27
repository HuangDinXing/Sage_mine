import hljs from "highlight.js"
import { Marked } from "marked"
import { markedHighlight } from "marked-highlight"
import markedKatex from "marked-katex-extension"

import { createApiEndpoint } from "@/lib/api/core"

import type { SynchronousOptions } from "marked-highlight"

const isAbsoluteUrl = (url: string): boolean => /^https?:\/\//u.test(url) || url.startsWith("//")

const createImageRenderer =
  () =>
  (token: { href: string; title: string | null; text: string }): string => {
    if (token.href === "") return token.text

    const finalUrl = isAbsoluteUrl(token.href) ? token.href : createApiEndpoint(token.href)
    const titleAttr = token.title != null ? ` title="${token.title}"` : ""

    return `<img src="${finalUrl}" alt="${token.text}"${titleAttr}>`
  }

const createHighlightOptions = (): SynchronousOptions => ({
  emptyLangClass: "hljs",
  langPrefix: "hljs language-",
  highlight(code, lang) {
    const language = hljs.getLanguage(lang) != null ? lang : "plaintext"
    return hljs.highlight(code, { language }).value
  },
})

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

    markedInstance.use(
      markedKatex({ throwOnError: true }),
      markedHighlight(createHighlightOptions()),
      markedDiagram(),
      {
        renderer: {
          image: createImageRenderer(),
        },
      }
    )

    return await markedInstance.parse(markdown)
  } catch (error: unknown) {
    console.warn("Error processing markdown:", error)
    return `Error processing markdown: ${error instanceof Error ? error.message : String(error)}`
  }
}

const markedDiagram = () => ({
  extensions: [
    {
      name: "diagram",
      level: "block" as const,
      start: (src: string) => src.indexOf("<diagram>"),
      tokenizer(src: string) {
        const match = /^<diagram>([\s\S]*?)<\/diagram>/iu.exec(src)
        if (match != null) {
          return {
            type: "diagram",
            raw: match[0],
            text: match[1].trim(),
            tokens: [],
          }
        }
      },
      renderer: (token: { text: string }) =>
        `<div data-mermaid="${token.text.replace(/"/gu, "&quot;")}"></div>`,
    },
  ],
})
