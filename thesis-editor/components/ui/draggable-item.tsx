"use client"

import type React from "react"

import { cn } from "@/lib/utils"

interface DraggableItemProps {
  index: number
  onDragStart: (index: number) => void
  onDragEnter: (index: number) => void
  onDragEnd: () => void
  isDragging: boolean
  draggedOver: boolean
  children: React.ReactNode
  className?: string
}

export function DraggableItem({
  index,
  onDragStart,
  onDragEnter,
  onDragEnd,
  isDragging,
  draggedOver,
  children,
  className,
}: DraggableItemProps) {
  return (
    <div
      draggable
      className={cn(
        "transition-all duration-200",
        isDragging ? "opacity-50" : "opacity-100",
        draggedOver ? "border-t-2 border-primary" : "",
        className
      )}
      onDragEnd={onDragEnd}
      onDragEnter={() => onDragEnter(index)}
      onDragStart={() => onDragStart(index)}
      onDragOver={e => {
        e.preventDefault()
      }}
      onDrop={e => {
        e.preventDefault()
      }}
    >
      {children}
    </div>
  )
}
