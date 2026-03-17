import { useEffect, useRef } from "react"

export function useGlobalSave(onSave: () => void, enabled = true) {
  const callbackRef = useRef(onSave)
  callbackRef.current = onSave

  useEffect(() => {
    if (!enabled) return

    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s") {
        e.preventDefault()
        callbackRef.current()
      }
    }

    window.addEventListener("keydown", onKeyDown, { capture: true })
    return () => window.removeEventListener("keydown", onKeyDown, { capture: true })
  }, [enabled])
}
