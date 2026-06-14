"use client"

import React, { createContext, useContext, useMemo } from "react"

import {
  closestCenter,
  DndContext,
  KeyboardSensor,
  PointerSensor,
  TouchSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core"
import { restrictToParentElement, restrictToVerticalAxis } from "@dnd-kit/modifiers"
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  useSortable,
  verticalListSortingStrategy,
} from "@dnd-kit/sortable"
import { CSS } from "@dnd-kit/utilities"
import { GripVertical } from "lucide-react"

import { cn } from "@/lib/utils"

import type { DragEndEvent } from "@dnd-kit/core"

// The row dims while it's being dragged.
const DRAGGING_OPACITY = 0.5

interface DraggableListProps<T> {
  items: T[]
  onItemsReorder: (newItems: T[]) => void
  renderItem: (item: T, index: number) => React.ReactNode
  getItemId: (item: T) => string
  className?: string
}

// Drag is activated only by the handle, so the row's inputs/buttons stay fully
// interactive (selecting text in an <input> never starts a drag). The handle's
// listeners reach <DragHandle> through this context — set by each sortable row.
type SortableHandleProps = Pick<
  ReturnType<typeof useSortable>,
  "attributes" | "listeners" | "setActivatorNodeRef"
>

const DragHandleContext = createContext<SortableHandleProps | null>(null)

export function DraggableList<T>({
  items,
  onItemsReorder,
  renderItem,
  getItemId,
  className,
}: DraggableListProps<T>) {
  // PointerSensor only starts a drag after an 8px move (so a click/text-select
  // on the handle isn't a drag); TouchSensor needs a short press-and-hold so a
  // scroll gesture isn't mistaken for a drag.
  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 8 } }),
    useSensor(TouchSensor, { activationConstraint: { delay: 200, tolerance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates })
  )

  const ids = items.map(getItemId)

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event
    if (over === null || active.id === over.id) return

    const oldIndex = ids.indexOf(String(active.id))
    const newIndex = ids.indexOf(String(over.id))
    if (oldIndex === -1 || newIndex === -1) return

    onItemsReorder(arrayMove(items, oldIndex, newIndex))
  }

  return (
    <DndContext
      collisionDetection={closestCenter}
      modifiers={[restrictToVerticalAxis, restrictToParentElement]}
      sensors={sensors}
      onDragEnd={handleDragEnd}
    >
      <SortableContext items={ids} strategy={verticalListSortingStrategy}>
        <div className={className}>
          {items.map((item, index) => (
            <SortableRow key={getItemId(item)} id={getItemId(item)}>
              {renderItem(item, index)}
            </SortableRow>
          ))}
        </div>
      </SortableContext>
    </DndContext>
  )
}

function SortableRow({ id, children }: { id: string; children: React.ReactNode }) {
  const {
    attributes,
    listeners,
    setActivatorNodeRef,
    setNodeRef,
    transform,
    transition,
    isDragging,
  } = useSortable({ id })

  const style: React.CSSProperties = {
    transform: CSS.Transform.toString(transform),
    transition,
    opacity: isDragging ? DRAGGING_OPACITY : undefined,
    zIndex: isDragging ? 1 : undefined,
  }

  const handleProps = useMemo<SortableHandleProps>(
    () => ({ attributes, listeners, setActivatorNodeRef }),
    [attributes, listeners, setActivatorNodeRef]
  )

  return (
    <div ref={setNodeRef} style={style}>
      <DragHandleContext.Provider value={handleProps}>{children}</DragHandleContext.Provider>
    </div>
  )
}

// Render inside a DraggableList item to expose the only drag-activating area.
export function DragHandle({ className, label }: { className?: string; label?: string }) {
  const ctx = useContext(DragHandleContext)
  if (ctx === null) {
    throw new Error("DragHandle must be rendered inside a DraggableList item")
  }
  const { attributes, listeners, setActivatorNodeRef } = ctx

  // touch-none keeps the browser from scrolling while the TouchSensor drags.
  const handleClass = cn(
    "flex shrink-0 cursor-grab touch-none items-center text-muted-foreground active:cursor-grabbing",
    className
  )

  return (
    <button
      ref={setActivatorNodeRef}
      aria-label={label}
      className={handleClass}
      type="button"
      {...attributes}
      {...listeners}
    >
      <GripVertical className="h-4 w-4" />
    </button>
  )
}
