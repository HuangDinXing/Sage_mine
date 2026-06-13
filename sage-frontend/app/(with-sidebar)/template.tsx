"use client"

import type { ReactNode } from "react"

import { motion, useReducedMotion } from "framer-motion"

// A template re-mounts on every navigation in this group, fading the page in.
// It sits below the layout that owns the sidebar/header, so only the content
// area animates. `flex flex-1 flex-col` keeps the wrapper layout-neutral so
// pages that fill height still work.
const FADE_SECONDS = 0.2

export default function WithSidebarTemplate({ children }: { children: ReactNode }) {
  const reduceMotion = useReducedMotion()

  return (
    <motion.div
      animate={{ opacity: 1 }}
      className="flex flex-1 flex-col"
      initial={{ opacity: 0 }}
      transition={{ duration: reduceMotion ? 0 : FADE_SECONDS, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  )
}
