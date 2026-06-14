/**
 * remark-math only recognises `$…$` / `$$…$$`. Pandoc sources (the backend uses
 * `from: markdown-raw_tex`) also use the LaTeX delimiters `\[ … \]` (display)
 * and `\( … \)` (inline). Those would otherwise pass through as literal text and
 * get mangled by markdown emphasis (stray `*`, broken subscripts), so rewrite
 * them to dollar delimiters before rendering — skipping fenced and inline code
 * so code samples are left untouched.
 */

// Capturing split keeps code segments at odd indices; even indices are prose.
const CODE_SEGMENT = /(```[\s\S]*?```|`[^`]*`)/gu

const convert = (text: string): string =>
  text
    .replace(/\\\[/gu, () => "$$")
    .replace(/\\\]/gu, () => "$$")
    .replace(/\\\(/gu, () => "$")
    .replace(/\\\)/gu, () => "$")

export const normalizeMath = (markdown: string): string =>
  markdown
    .split(CODE_SEGMENT)
    .map((segment, index) => (index % 2 === 0 ? convert(segment) : segment))
    .join("")
