"use client"

import { AlignCenter, AlignLeft, AlignRight, Plus, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import type { Alignment, TableData } from "@/features/thesis-editor/lib/table-markdown"
import { cn } from "@/lib/utils"

interface TableGridEditorProps {
  data: TableData
  onHeaderChange: (index: number, value: string) => void
  onCellChange: (rowIndex: number, colIndex: number, value: string) => void
  onAlignmentChange: (index: number, alignment: Alignment) => void
  onAddRow: () => void
  onRemoveRow: (index: number) => void
  onAddColumn: () => void
  onRemoveColumn: (index: number) => void
}

const ALIGN_OPTIONS: { value: Alignment; Icon: typeof AlignLeft }[] = [
  { value: "left", Icon: AlignLeft },
  { value: "center", Icon: AlignCenter },
  { value: "right", Icon: AlignRight },
]

const AlignmentControls = ({
  current,
  onChange,
}: {
  current: Alignment
  onChange: (alignment: Alignment) => void
}) => (
  <div className="flex justify-center gap-1">
    {ALIGN_OPTIONS.map(({ value, Icon }) => (
      <Button
        key={value}
        className={cn("h-6 w-6", current === value && "bg-muted")}
        size="icon"
        variant="ghost"
        onClick={() => onChange(value)}
      >
        <Icon className="h-3 w-3" />
      </Button>
    ))}
  </div>
)

const HeaderCell = ({
  header,
  index,
  alignment,
  canRemove,
  onHeaderChange,
  onAlignmentChange,
  onRemoveColumn,
}: {
  header: string
  index: number
  alignment: Alignment
  canRemove: boolean
  onHeaderChange: (index: number, value: string) => void
  onAlignmentChange: (index: number, alignment: Alignment) => void
  onRemoveColumn: (index: number) => void
}) => (
  <th className="border-r p-2">
    <div className="flex flex-col gap-2">
      <Input
        className="text-center"
        value={header}
        onChange={(e) => onHeaderChange(index, e.target.value)}
      />
      <AlignmentControls current={alignment} onChange={(a) => onAlignmentChange(index, a)} />
      <Button
        className="mx-auto h-6 w-6"
        disabled={!canRemove}
        size="icon"
        variant="ghost"
        onClick={() => onRemoveColumn(index)}
      >
        <Trash2 className="h-3 w-3" />
      </Button>
    </div>
  </th>
)

export const TableGridEditor = ({
  data,
  onHeaderChange,
  onCellChange,
  onAlignmentChange,
  onAddRow,
  onRemoveRow,
  onAddColumn,
  onRemoveColumn,
}: TableGridEditorProps) => {
  const t = useTranslations("thesisEditor.tools")
  const canRemoveColumn = data.headers.length > 1
  const canRemoveRow = data.rows.length > 1

  return (
    <div className="overflow-hidden rounded-md border">
      <div className="overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-muted/50">
              <th className="border-r p-2" />
              {data.headers.map((header, index) => (
                <HeaderCell
                  // eslint-disable-next-line react/no-array-index-key -- a column's position is its identity here
                  key={index}
                  alignment={data.alignments.at(index) ?? "left"}
                  canRemove={canRemoveColumn}
                  header={header}
                  index={index}
                  onAlignmentChange={onAlignmentChange}
                  onHeaderChange={onHeaderChange}
                  onRemoveColumn={onRemoveColumn}
                />
              ))}
              <th className="w-10 p-2">
                <Button size="icon" variant="ghost" onClick={onAddColumn}>
                  <Plus className="h-4 w-4" />
                </Button>
              </th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row, rowIndex) => (
              <tr
                // eslint-disable-next-line react/no-array-index-key -- a row's position is its identity here
                key={rowIndex}
                className={rowIndex % 2 === 0 ? "bg-background" : "bg-muted/20"}
              >
                <td className="border-r p-2">
                  <Button
                    className="h-6 w-6"
                    disabled={!canRemoveRow}
                    size="icon"
                    variant="ghost"
                    onClick={() => onRemoveRow(rowIndex)}
                  >
                    <Trash2 className="h-3 w-3" />
                  </Button>
                </td>
                {row.map((cell, colIndex) => (
                  <td
                    // eslint-disable-next-line react/no-array-index-key -- a cell's position is its identity here
                    key={colIndex}
                    className="border-r p-2"
                  >
                    <Input
                      value={cell}
                      className={cn(
                        data.alignments.at(colIndex) === "center" && "text-center",
                        data.alignments.at(colIndex) === "right" && "text-right"
                      )}
                      onChange={(e) => onCellChange(rowIndex, colIndex, e.target.value)}
                    />
                  </td>
                ))}
                <td className="p-2" />
              </tr>
            ))}
            <tr>
              <td className="p-2" colSpan={data.headers.length + 2}>
                <Button className="w-full" variant="ghost" onClick={onAddRow}>
                  <Plus className="mr-2 h-4 w-4" />
                  {t("addRow")}
                </Button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  )
}
