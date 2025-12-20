"use client"

import { FileSearch, MoreVertical, Trash2, TrendingUp } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import type { Thesis } from "@/types"

export interface ThesisCardActionsProps {
  onDelete: (id: string) => void
  onTriggerAnalysis: (id: string) => void
  onViewAnalysis: (id: string) => void
  thesis: Thesis
}

export const ThesisCardActions = ({
  onDelete,
  onTriggerAnalysis,
  onViewAnalysis,
  thesis,
}: ThesisCardActionsProps) => (
  <DropdownMenu>
    <DropdownMenuTrigger asChild>
      <Button
        aria-label="Open thesis actions"
        className="h-8 w-8"
        size="icon"
        title="Actions"
        variant="ghost"
        onClick={e => {
          e.preventDefault()
          e.stopPropagation()
        }}
      >
        <MoreVertical className="h-4 w-4" />
      </Button>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end">
      <DropdownMenuLabel>Actions</DropdownMenuLabel>
      <DropdownMenuSeparator />
      {thesis.analysis_task?.status === "completed" ? (
        <DropdownMenuItem onClick={() => onViewAnalysis(thesis.id)}>
          <FileSearch className="mr-2 h-4 w-4" />
          View Analysis Results
        </DropdownMenuItem>
      ) : null}
      <DropdownMenuItem
        disabled={
          thesis.analysis_task?.status === "processing" ||
          thesis.analysis_task?.status === "pending"
        }
        onClick={() => onTriggerAnalysis(thesis.id)}
      >
        <TrendingUp className="mr-2 h-4 w-4" />
        {thesis.analysis_task ? "Re-analyze" : "Start Analysis"}
      </DropdownMenuItem>
      <DropdownMenuSeparator />
      <DropdownMenuItem
        className="text-destructive focus:text-destructive"
        onClick={() => onDelete(thesis.id)}
      >
        <Trash2 className="mr-2 h-4 w-4" />
        Delete Thesis
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
)

export default ThesisCardActions
