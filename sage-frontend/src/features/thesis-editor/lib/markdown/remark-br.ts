/**
 * Converts literal `<br>` inline HTML into hard line breaks. The conversion
 * backends keep `<br>` inside table cells (GFM has no other syntax for a
 * multi-line cell), but react-markdown drops raw HTML for XSS safety, so
 * without this the cell's lines run together. Only exact `<br>` tags are
 * converted; all other raw HTML stays dropped.
 */

interface MdastNode {
  type: string
  value?: string
  children?: MdastNode[]
}

const BR_TAG = /^<br\s*\/?>$/iu

const visit = (node: MdastNode): void => {
  if (node.children == null) return
  for (const child of node.children) {
    if (
      child.type === "html" &&
      typeof child.value === "string" &&
      BR_TAG.test(child.value.trim())
    ) {
      child.type = "break"
      child.value = undefined
    }
    visit(child)
  }
}

export const remarkBr = () => (tree: MdastNode) => {
  visit(tree)
}
