"use client"

import { useDrag } from "@/hooks/use-drag"
import React from "react"
import { DraggableItem } from "./draggable-item"

interface DraggableListProps<T> {
  items: T[]
  onItemsReorder: (newItems: T[]) => void
  renderItem: (item: T, index: number) => React.ReactNode
  getItemId: (item: T) => string
  className?: string
}

export function DraggableList<T>({
  items,
  onItemsReorder,
  renderItem,
  getItemId,
  className,
}: DraggableListProps<T>) {
  const { getDragItemClass, handleDragStart, handleDragEnter, handleDragEnd } = useDrag({
    items,
    onItemsReorder,
  })

  return (
    <div className={className}>
      {items.map((item, index) => {
        const { isDragging, draggedOver } = getDragItemClass(index)

        return (
          <DraggableItem
            key={getItemId(item)}
            index={index}
            onDragStart={() => handleDragStart(index)}
            onDragEnter={() => handleDragEnter(index)}
            onDragEnd={handleDragEnd}
            isDragging={isDragging}
            draggedOver={draggedOver}
          >
            {renderItem(item, index)}
          </DraggableItem>
        )
      })}
    </div>
  )
}
