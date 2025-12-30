import { useState } from "react"

interface UseDragProps<T> {
  items: T[]
  onItemsReorder: (newItems: T[]) => void
}

interface UseDragReturn {
  handleDragStart: (index: number) => void
  handleDragEnter: (index: number) => void
  handleDragEnd: () => void
  getDragItemClass: (index: number) => {
    isDragging: boolean
    draggedOver: boolean
  }
}

export function useDrag<T>({ items, onItemsReorder }: UseDragProps<T>): UseDragReturn {
  const [draggedItemIndex, setDraggedItemIndex] = useState<number | null>(null)
  const [dragOverItemIndex, setDragOverItemIndex] = useState<number | null>(null)

  const handleDragStart = (index: number) => {
    setDraggedItemIndex(index)
  }

  const handleDragEnter = (index: number) => {
    setDragOverItemIndex(index)
  }

  const handleDragEnd = () => {
    if (
      draggedItemIndex !== null &&
      dragOverItemIndex !== null &&
      draggedItemIndex !== dragOverItemIndex
    ) {
      // 直接在这里处理 reorder 逻辑
      const newItems = [...items]
      const [movedItem] = newItems.splice(draggedItemIndex, 1)
      newItems.splice(dragOverItemIndex, 0, movedItem)
      onItemsReorder(newItems)
    }

    // Reset drag state
    setDraggedItemIndex(null)
    setDragOverItemIndex(null)
  }

  const getDragItemClass = (index: number) => ({
    isDragging: draggedItemIndex === index,
    draggedOver: dragOverItemIndex === index,
  })

  return {
    handleDragStart,
    handleDragEnter,
    handleDragEnd,
    getDragItemClass,
  }
}
