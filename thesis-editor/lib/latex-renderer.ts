import katex from "katex"

// Import KaTeX CSS in a way that works with Next.js
import "katex/dist/katex.min.css"

/**
 * Renders LaTeX to HTML
 * @param latex The LaTeX string to render
 * @param displayMode Whether to render in display mode (block equation) or inline
 * @returns The rendered HTML
 */
export function renderLatex(latex: string, displayMode = false): string {
  try {
    return katex.renderToString(latex, {
      displayMode,
      throwOnError: false,
      output: "html",
      trust: true,
      strict: false,
      macros: {
        // Add any custom macros here
        "\\R": "\\mathbb{R}",
      },
    })
  } catch (error) {
    console.error("LaTeX rendering error:", error)
    return `<span class="text-red-500">LaTeX Error: ${
      error instanceof Error ? error.message : "Unknown error"
    }</span>`
  }
}

/**
 * Processes a text string and renders any LaTeX expressions within it
 * @param text The text containing LaTeX expressions
 * @returns The text with LaTeX expressions rendered as HTML
 */
export function processLatexInText(text: string): string {
  if (text === "") return ""

  // Process inline LaTeX: $...$
  let processed = text.replace(/\$([^$]+)\$/gu, (match, latex) => {
    try {
      return renderLatex(latex, false)
    } catch (e) {
      console.error("Inline LaTeX error:", e)
      return match
    }
  })

  // Process display LaTeX: $$...$$
  processed = processed.replace(/\$\$([^$]+)\$\$/gu, (match, latex) => {
    try {
      return `<div class="math-display">${renderLatex(latex, true)}</div>`
    } catch (e) {
      console.error("Display LaTeX error:", e)
      return match
    }
  })

  return processed
}
