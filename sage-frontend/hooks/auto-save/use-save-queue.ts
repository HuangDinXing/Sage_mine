import { useCallback, useRef } from "react"

export interface SaveItem {
  content: string
  timestamp: number
  id: string
}

export interface SaveQueueState {
  queue: SaveItem[]
  isProcessing: boolean
  lastSavedContent: string
  lastSaveTime: number
}

interface UseSaveQueueOptions {
  onSave: (content: string) => Promise<boolean>
  defaultContent?: string
}

export const useSaveQueue = ({ onSave, defaultContent = "" }: UseSaveQueueOptions) => {
  const stateRef = useRef<SaveQueueState>({
    queue: [],
    isProcessing: false,
    lastSavedContent: defaultContent,
    lastSaveTime: 0,
  })

  const processQueue = useCallback(async () => {
    const state = stateRef.current
    if (state.isProcessing || state.queue.length === 0) return

    state.isProcessing = true

    try {
      while (state.queue.length > 0) {
        const saveItem = state.queue.shift()!

        if (saveItem.content === state.lastSavedContent) continue

        const success = await onSave(saveItem.content)
        if (!success) {
          state.queue.unshift(saveItem)
          break
        }

        state.lastSavedContent = saveItem.content
        state.lastSaveTime = Date.now()
      }
    } catch (error) {
      console.error("Save failed:", error)
    } finally {
      state.isProcessing = false
    }
  }, [onSave])

  const enqueueSave = useCallback(
    (content: string) => {
      const state = stateRef.current
      const now = Date.now()

      if (content === state.lastSavedContent || now - state.lastSaveTime <= 1000) return

      state.queue = state.queue.filter(item => item.content !== content)
      state.queue.push({
        content,
        timestamp: now,
        id: Math.random().toString(36).substring(2, 9),
      })

      processQueue()
    },
    [processQueue]
  )

  return {
    enqueueSave,
    getQueueLength: () => stateRef.current.queue.length,
    isProcessing: () => stateRef.current.isProcessing,
    getLastSavedContent: () => stateRef.current.lastSavedContent,
  }
}
