import * as prettierPluginMarkdown from "prettier/parser-markdown"
import * as prettier from "prettier/standalone"

const formatBlockLatex = (text: string) =>
  text.replace(
    /\$\$(.*?)\$\$/gu,
    (match: string, body: string, offset: number, str: string): string => {
      const before = str.slice(0, offset)
      const after = str.slice(offset + match.length)
      const prefix = before !== "\n\n" ? "\n\n" : ""
      const suffix = after !== "\n\n" ? "\n\n" : ""
      return `${prefix}$$\n${body}\n$$${suffix}`
    }
  )

const formatInlineLatex = (text: string) =>
  text.replace(
    /(?<!\$)\$([^$]+?)\$(?!\$)/gu,
    (match: string, body: string, offset: number, str: string): string => {
      const start = offset
      const end = offset + match.length
      const before = start > 0 ? str.charAt(start - 1) : ""
      const after = end < str.length ? str.charAt(end) : ""
      const prefix = before !== " " && before !== "\n" ? " " : ""
      const suffix = after !== " " && after !== "\n" ? " " : ""
      return `${prefix}$${body}$${suffix}`
    }
  )

const formatLatex = (text: string) => formatInlineLatex(formatBlockLatex(text))

export const formatThesis = async (content: string) =>
  await prettier.format(formatLatex(content), {
    parser: "markdown",
    proseWrap: undefined,
    printWidth: undefined,
    tabWidth: 2,
    endOfLine: "lf",
    plugins: [prettierPluginMarkdown],
  })
