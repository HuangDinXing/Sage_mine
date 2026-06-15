"use client"

import { useEffect, useRef, useState } from "react"

import type { SideView } from "@/features/thesis-editor/components/types"

// Release the pinned width only once the open animation has fully settled.
const SETTLE_MS = 200

// Slides the editor side panel in/out instead of squishing it (the shadcn
// sidebar look), while keeping the panel drag-resizable. react-resizable-panels
// collapses by shrinking flex-grow, which would reflow the content; pinning it
// to its open width *only during the animation* makes it translate and clip
// instead. At rest the width is released (auto) so dragging still resizes.
export function useSidePanelSlide(sideView: SideView) {
  const cardRef = useRef<HTMLDivElement>(null)
  const [slideWidth, setSlideWidth] = useState<number>()

  useEffect(() => {
    const card = cardRef.current
    if (card === null) return

    // Closing: pin the open width so the content slides out; stays pinned while
    // collapsed so the next open slides back in from it.
    if (sideView === "off") {
      setSlideWidth(card.clientWidth)
      return
    }

    // Opening: hold the pinned width through the expand, then release to auto.
    const timer = window.setTimeout(() => setSlideWidth(undefined), SETTLE_MS)
    return () => window.clearTimeout(timer)
  }, [sideView])

  return { cardRef, slideWidth }
}
