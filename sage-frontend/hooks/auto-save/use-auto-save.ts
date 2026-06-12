import { useCallback, useEffect, useRef } from "react"

import { useSaveQueue } from "./use-save-queue"

export interface AutoSaveOptions {
  onSave: (content: string) => Promise<boolean>
  defaultContent?: string
}

// Default auto-save delay in milliseconds
const DEFAULT_AUTO_SAVE_DELAY = 60000

export const useAutoSave = ({ onSave, defaultContent }: AutoSaveOptions) => {
  const { enqueueSave } = useSaveQueue({ onSave, defaultContent })
  const timeoutRef = useRef<NodeJS.Timeout | null>(null)

  const clearTimer = useCallback(() => {
    if (timeoutRef.current == null) {
      return
    }

    clearTimeout(timeoutRef.current)
    timeoutRef.current = null
  }, [])

  const onChange = useCallback(
    (content: string) => {
      clearTimer()
      timeoutRef.current = setTimeout(() => enqueueSave(content), DEFAULT_AUTO_SAVE_DELAY)
    },
    [enqueueSave, clearTimer]
  )

  const onBlur = useCallback(
    (content: string) => {
      clearTimer()
      enqueueSave(content)
    },
    [enqueueSave, clearTimer]
  )

  // Clear any pending auto-save on unmount
  useEffect(() => () => clearTimer(), [clearTimer])

  return { onChange, onBlur }
}
