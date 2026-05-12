"use client"

import { motion, type MotionStyle, type Transition } from "framer-motion"

import { cn } from "@/lib/utils"

interface BorderBeamProps {
  /** Width (px) of the moving beam square; controls beam length. */
  size?: number
  /** Seconds for one full loop around the border. */
  duration?: number
  /** Animation delay in seconds. */
  delay?: number
  /** Gradient start color. */
  colorFrom?: string
  /** Gradient end color. */
  colorTo?: string
  /** Override motion transition. */
  transition?: Transition
  /** Class applied to the moving beam element. */
  className?: string
  /** Inline style applied to the moving beam element. */
  style?: React.CSSProperties
  /** Reverse direction. */
  reverse?: boolean
  /** Starting offset (0–100). */
  initialOffset?: number
  /** Visible border ring width in px. */
  borderWidth?: number
  /** Corner radius of the rectangular path the beam follows. */
  pathRadius?: number
}

export const BorderBeam = ({
  className,
  size = 50,
  delay = 0,
  duration = 6,
  colorFrom = "#ffaa40",
  colorTo = "#9c40ff",
  transition,
  style,
  reverse = false,
  initialOffset = 0,
  borderWidth = 1,
  pathRadius = 0,
}: BorderBeamProps) => {
  return (
    <div
      className="pointer-events-none absolute inset-0 rounded-[inherit]"
      style={{
        padding: `${borderWidth}px`,
        WebkitMask:
          "linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)",
        WebkitMaskComposite: "xor",
        mask: "linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0)",
        maskComposite: "exclude",
      }}
    >
      <motion.div
        className={cn("absolute aspect-square", className)}
        style={
          {
            width: size,
            offsetPath: `rect(0 auto auto 0 round ${pathRadius}px)`,
            background: `linear-gradient(to left, ${colorFrom}, ${colorTo}, transparent)`,
            ...style,
          } as MotionStyle
        }
        initial={{ offsetDistance: `${initialOffset}%` }}
        animate={{
          offsetDistance: reverse
            ? [`${100 - initialOffset}%`, `${-initialOffset}%`]
            : [`${initialOffset}%`, `${100 + initialOffset}%`],
        }}
        transition={{
          repeat: Infinity,
          ease: "linear",
          duration,
          delay: -delay,
          ...transition,
        }}
      />
    </div>
  )
}
