"use client"

import ReactMarkdown from "react-markdown"
import rehypeHighlight from "rehype-highlight"
import rehypeKatex from "rehype-katex"
import remarkGfm from "remark-gfm"
import remarkMath from "remark-math"

import Image from "next/image"

import { createApiEndpoint } from "@/lib/api/core"
import type { Thesis } from "@/types"

interface ThesisPreviewProps {
  thesis: Thesis
}

const imageRenderer: React.ComponentType<React.ImgHTMLAttributes<HTMLImageElement>> = props => {
  const { src } = props
  if (typeof src !== "string" || !src) return null
  const isAbsolute = /^https?:\/\//u.test(src) || src.startsWith("//")
  const finalUrl = isAbsolute ? src : createApiEndpoint(src)
  return (
    <Image
      alt={props.alt ?? ""}
      height={400}
      loading="lazy"
      src={finalUrl}
      style={{ maxWidth: "100%", height: "auto" }}
      width={600}
    />
  )
}

export function ThesisPreview({ thesis }: ThesisPreviewProps) {
  if (!thesis.content) return null

  return (
    <div className="h-full overflow-auto p-4">
      <div className="markdown-content prose max-w-none dark:prose-invert">
        <ReactMarkdown
          components={{ img: imageRenderer }}
          rehypePlugins={[rehypeKatex, rehypeHighlight]}
          remarkPlugins={[remarkGfm, remarkMath]}
        >
          {thesis.content}
        </ReactMarkdown>
      </div>
    </div>
  )
}
