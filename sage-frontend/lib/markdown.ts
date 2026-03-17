import DOMPurify from "dompurify"
import hljs from "highlight.js"
import { marked } from "marked"
import { markedHighlight } from "marked-highlight"
import markedKatex from "marked-katex-extension"

import { createApiEndpoint } from "@/lib/api/core"

const imageRenderer =
  () =>
  (token: { href: string; title: string | null; text: string }): string => {
    if (token.href === "") return token.text

    const isAbsolute = /^https?:\/\//u.test(token.href) || token.href.startsWith("//")
    const finalUrl = isAbsolute ? token.href : createApiEndpoint(token.href)
    const titleAttr = token.title != null ? ` title="${token.title}"` : ""

    return `<img src="${finalUrl}" alt="${token.text}" ${titleAttr} style="max-width:100%;height:auto" loading="lazy" height="800" width="1200" />`
  }

marked.use(
  markedHighlight({
    highlight: (code, lang) =>
      hljs.getLanguage(lang) != null
        ? hljs.highlight(code, { language: lang }).value
        : hljs.highlightAuto(code).value,
  })
)

marked.use(markedKatex({ output: "html", throwOnError: false }))

marked.use({
  renderer: {
    image: imageRenderer(),
  },
})

export const renderMarkdown = async (content: string) => {
  const rawHtml = await marked.parse(content)

  return DOMPurify.sanitize(rawHtml)
}
