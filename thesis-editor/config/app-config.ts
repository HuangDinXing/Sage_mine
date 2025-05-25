export const APP_CONFIG = {
  // Feature flags
  features: {
    darkMode: true,
    autosave: true,
    latex: true,
    tableEditor: true,
    aiOptimize: true,
  },

  // Default values
  defaults: {
    markdown: `# Hello, World!

This is a **Markdown** editor with _formatting_.

## Features
- Markdown Preview
- DOCX Export
- AI Chat Interface
- Markdown Editing
- LaTeX Support: $E = mc^2$
- Table Editor
- AI Optimization

### Code Example
\`\`\`javascript
function hello() {
  console.log("Hello, world!");
}
\`\`\`

> This is a blockquote.

![Image](https://placeholder.svg?height=100&width=200)

## LaTeX Example
$$
\\frac{d}{dx}\\left( \\int_{0}^{x} f(u)\\,du\\right)=f(x)
$$

## Table Example
| Header 1 | Header 2 | Header 3 |
|----------|----------|----------|
| Cell 1   | Cell 2   | Cell 3   |
| Cell 4   | Cell 5   | Cell 6   |
`,
    autosaveInterval: 2000, // milliseconds
  },

  // Editor settings
  editor: {
    lineHeight: 21, // pixels
    tabSize: 2,
  },
}

// Types
export interface Author {
  id: string
  name: string
  email: string
}

export interface DocumentMetadata {
  title: string
  authors: Author[]
  keywords: string[]
  references: string[]
}

export interface ManagedImage {
  id: string
  src: string
  alt: string
  type: "upload" | "url" | "ai"
  timestamp: Date
}

export interface EditorHistoryState {
  past: string[]
  present: string
  future: string[]
}

export type EditorMode = "edit" | "metadata" | "images"
export type PreviewTab = "markdown" | "docx" | "chat"
