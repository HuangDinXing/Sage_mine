"use client"

import { useEffect, useState } from "react"

/**
 * Returns a debounced copy of `value` that only updates after `delayMs` of
 * quiescence. A non-positive delay disables debouncing and returns the live
 * value, which is what streaming consumers (chat) want.
 */
export const useDebouncedValue = <T>(value: T, delayMs: number): T => {
  const [debounced, setDebounced] = useState(value)

  useEffect(() => {
    if (delayMs <= 0) return
    const timer = setTimeout(() => {
      setDebounced(value)
    }, delayMs)
    return () => clearTimeout(timer)
  }, [value, delayMs])

  return delayMs <= 0 ? value : debounced
}
