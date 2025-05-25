"use client"

import type React from "react"
import { useState, useRef } from "react"

import { cn } from "@/lib/utils"

interface DraggableItemProps {
  id: string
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
  id,
  index,
  onDragStart,
  onDragEnter,
  onDragEnd,
  isDragging,
  draggedOver,
  children,
  className,
}: DraggableItemProps) {
  const [isDraggedOver, setIsDraggedOver] = useState(false)
  const itemRef = useRef<HTMLDivElement>(null)

  return (
    <div
      ref={itemRef}
      draggable
      className={cn(
        "transition-all duration-200",
        isDragging ? "opacity-50" : "opacity-100",
        draggedOver ? "border-t-2 border-primary" : "",
        className
      )}
      onDragEnd={onDragEnd}
      onDragEnter={() => onDragEnter(index)}
      onDragLeave={() => setIsDraggedOver(false)}
      onDragStart={() => onDragStart(index)}
      onDragOver={e => {
        e.preventDefault()
        setIsDraggedOver(true)
      }}
      onDrop={e => {
        e.preventDefault()
        setIsDraggedOver(false)
      }}
    >
      {children}
    </div>
  )
}
