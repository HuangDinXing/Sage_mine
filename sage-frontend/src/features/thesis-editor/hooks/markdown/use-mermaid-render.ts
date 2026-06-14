"use client"

import type { RefObject } from "react"
import { useEffect, useRef, useState } from "react"

import mermaid from "mermaid"
import { useTranslations } from "next-intl"

interface MermaidRender {
  svgContent: string
  loading: boolean
  error: string | null
  previewRef: RefObject<HTMLDivElement | null>
}

// Parse and render a mermaid source to SVG, tracking loading/error state and
// binding interaction handlers once the preview node is mounted.
export const useMermaidRender = (source: string, id: string): MermaidRender => {
  const t = useTranslations("thesisEditor.shared")
  const [svgContent, setSvgContent] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const previewRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    let isMounted = true

    const render = async () => {
      setLoading(true)
      try {
        await mermaid.parse(source)
        const { svg, bindFunctions } = await mermaid.render(`mermaid-diagram-${id}`, source)
        if (!isMounted) return
        setSvgContent(svg)
        setLoading(false)
        if (previewRef.current != null) {
          bindFunctions?.(previewRef.current)
        }
      } catch (err: unknown) {
        if (!isMounted) return
        setError(t("mermaidRenderError", { error: String(err) }))
        setLoading(false)
      }
    }

    render().catch(() => undefined)

    return () => {
      isMounted = false
    }
  }, [id, source, t])

  return { svgContent, loading, error, previewRef }
}
