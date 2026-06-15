"use client"

import type { ReactNode } from "react"

import { AnimatePresence, motion, useReducedMotion } from "motion/react"

interface TabTransitionProps {
  transitionKey: string
  /** null fades the current content out, leaving nothing behind. */
  children: ReactNode
  className?: string
}

// initial={false} keeps panels from fading on first mount — only later switches.
export function TabTransition({ transitionKey, children, className }: TabTransitionProps) {
  const reduceMotion = useReducedMotion()

  return (
    <AnimatePresence initial={false} mode="wait">
      {children != null ? (
        <motion.div
          key={transitionKey}
          animate={{ opacity: 1, y: 0 }}
          className={className}
          exit={reduceMotion === true ? { opacity: 0 } : { opacity: 0, y: -6 }}
          initial={reduceMotion === true ? { opacity: 0 } : { opacity: 0, y: 6 }}
          transition={{ duration: 0.15, ease: "easeOut" }}
        >
          {children}
        </motion.div>
      ) : null}
    </AnimatePresence>
  )
}
