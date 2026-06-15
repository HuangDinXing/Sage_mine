"use client"

import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { MIN_COLS, MIN_ROWS } from "@/features/thesis-editor/hooks/tools/use-table-editor"

// Clamp empty/NaN and any value below the minimum up to `fallback`; a bare
// NaN guard would let a typed 0 or negative through and yield an empty table.
const parseDimension = (raw: string, fallback: number): number => {
  const parsed = Number.parseInt(raw, 10)
  return Number.isNaN(parsed) || parsed < fallback ? fallback : parsed
}

interface TableDimensionsFormProps {
  numRows: number
  numCols: number
  onRowsChange: (value: number) => void
  onColsChange: (value: number) => void
  onInitialize: () => void
}

export const TableDimensionsForm = ({
  numRows,
  numCols,
  onRowsChange,
  onColsChange,
  onInitialize,
}: TableDimensionsFormProps) => {
  const t = useTranslations("thesisEditor.tools")

  return (
    <div className="flex items-center gap-4">
      <div className="flex-1 space-y-2">
        <Label htmlFor="num-rows">{t("rowsLabel")}</Label>
        <Input
          id="num-rows"
          max="10"
          min={MIN_ROWS}
          type="number"
          value={numRows}
          onChange={(e) => onRowsChange(parseDimension(e.target.value, MIN_ROWS))}
        />
      </div>
      <div className="flex-1 space-y-2">
        <Label htmlFor="num-cols">{t("columnsLabel")}</Label>
        <Input
          id="num-cols"
          max="10"
          min={MIN_COLS}
          type="number"
          value={numCols}
          onChange={(e) => onColsChange(parseDimension(e.target.value, MIN_COLS))}
        />
      </div>
      <Button className="mt-8" onClick={onInitialize}>
        {t("initialize")}
      </Button>
    </div>
  )
}
