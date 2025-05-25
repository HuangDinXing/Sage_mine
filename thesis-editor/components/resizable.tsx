"use client"

import React, { useEffect, useRef, useState } from "react"

import { cn } from "@/lib/utils"

// Constants for resizable panel configuration
const DEFAULT_LEFT_SIZE = 50
const DEFAULT_RIGHT_SIZE = 50
const MIN_PANEL_SIZE = 33.33
const FULL_WIDTH_PERCENT = 100

interface ResizablePanelProps {
  children: [React.ReactNode, React.ReactNode]
  className?: string
  defaultSizes?: [number, number]
  minSizes?: [number, number]
}

export function ResizablePanel({
  children,
  className,
  defaultSizes = [DEFAULT_LEFT_SIZE, DEFAULT_RIGHT_SIZE],
  minSizes = [MIN_PANEL_SIZE, MIN_PANEL_SIZE],
}: ResizablePanelProps) {
  const [sizes, setSizes] = useState(defaultSizes)
  const containerRef = useRef<HTMLDivElement>(null)
  const resizeHandleRef = useRef<HTMLDivElement>(null)
  const isDragging = useRef(false)
  const startX = useRef(0)
  const startSizes = useRef(sizes)

  useEffect(() => {
    const container = containerRef.current
    const resizeHandle = resizeHandleRef.current
    if (!container || !resizeHandle) return

    const onMouseDown = (e: MouseEvent) => {
      isDragging.current = true
      startX.current = e.clientX
      startSizes.current = sizes
      document.body.style.cursor = "col-resize"
      document.body.style.userSelect = "none"
    }

    const onMouseMove = (e: MouseEvent) => {
      if (!isDragging.current) return

      const containerWidth = container.getBoundingClientRect().width
      const deltaX = e.clientX - startX.current
      const deltaPercentage = (deltaX / containerWidth) * FULL_WIDTH_PERCENT

      const newLeftSize = Math.max(
        minSizes[0],
        Math.min(FULL_WIDTH_PERCENT - minSizes[1], startSizes.current[0] + deltaPercentage)
      )
      const newRightSize = FULL_WIDTH_PERCENT - newLeftSize

      setSizes([newLeftSize, newRightSize])
    }

    const onMouseUp = () => {
      isDragging.current = false
      document.body.style.removeProperty("cursor")
      document.body.style.removeProperty("user-select")
    }

    resizeHandle.addEventListener("mousedown", onMouseDown)
    document.addEventListener("mousemove", onMouseMove)
    document.addEventListener("mouseup", onMouseUp)

    return () => {
      resizeHandle.removeEventListener("mousedown", onMouseDown)
      document.removeEventListener("mousemove", onMouseMove)
      document.removeEventListener("mouseup", onMouseUp)
    }
  }, [sizes, minSizes])

  return (
    <div ref={containerRef} className={cn("flex h-full", className)}>
      <div className="overflow-auto" style={{ width: `${sizes[0]}%` }}>
        {children[0]}
      </div>
      <div
        ref={resizeHandleRef}
        className="w-1 cursor-col-resize bg-border transition-colors hover:w-1 hover:bg-primary"
      />
      <div className="overflow-auto" style={{ width: `${sizes[1]}%` }}>
        {children[1]}
      </div>
    </div>
  )
}
