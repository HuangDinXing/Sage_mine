import * as prettierPluginMarkdown from "prettier/parser-markdown"
import * as prettier from "prettier/standalone"

export const formatThesis = async (content: string) =>
  await prettier.format(content, {
    parser: "markdown",
    proseWrap: undefined,
    printWidth: undefined,
    tabWidth: 2,
    endOfLine: "lf",
    plugins: [prettierPluginMarkdown],
  })
