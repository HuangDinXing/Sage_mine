"use client"

import { useEffect, useRef, useState } from "react"

import mermaid from "mermaid"
import Zoom from "react-medium-image-zoom"

import { Skeleton } from "@/components/ui/skeleton"
import "react-medium-image-zoom/dist/styles.css"

mermaid.initialize({})

export const MermaidDiagram = (props: { source: string; id: string }) => {
  const { source, id } = props
  const [svgContent, setSvgContent] = useState<string>("")
  const [loading, setLoading] = useState<boolean>(true)
  const previewRef = useRef<HTMLDivElement>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let isMounted = true
    setLoading(true)
    const initializeMermaid = async () => {
      try {
        const { svg, bindFunctions } = await mermaid.render(`mermaid-diagram-${id}`, source)
        if (isMounted) {
          setSvgContent(svg)
          setLoading(false)
        }
        // 可選：如需互動功能
        if (previewRef.current) {
          bindFunctions?.(previewRef.current)
        }
      } catch (err: unknown) {
        setError(`Mermaid render error : ${err}`)
        setLoading(false)
      }
    }

    initializeMermaid()

    return () => {
      isMounted = false
    }
  }, [id, source])

  if (loading) {
    return (
      <Skeleton className="h-[500px] w-full max-w-[500px] overflow-hidden rounded border border-gray-200" />
    )
  }

  if (error) {
    return <div className="text-red-500">{error}</div>
  }

  return (
    <div className="relative max-h-[400px] max-w-[500px]">
      <Zoom>
        <div
          // eslint-disable-next-line react/no-danger
          dangerouslySetInnerHTML={{ __html: svgContent }}
          ref={previewRef}
          className="flex max-h-[400px] max-w-[500px] items-center justify-center overflow-hidden rounded border border-gray-200 bg-white"
          id={id}
        />
      </Zoom>
    </div>
  )
}
