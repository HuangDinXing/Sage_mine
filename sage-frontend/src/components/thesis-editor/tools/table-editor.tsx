"use client"

import { useState } from "react"

import { AlignCenter, AlignLeft, AlignRight, Plus, TableIcon, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"

interface TableEditorProps {
  open?: boolean
  onOpenChange?: (open: boolean) => void
  trigger?: React.ReactNode
  onInsert: (tableMarkdown: string) => void
}

type Alignment = "left" | "center" | "right"

interface TableData {
  headers: string[]
  rows: string[][]
  alignments: Alignment[]
}

export function TableEditor({
  open: controlledOpen,
  onOpenChange,
  trigger,
  onInsert,
}: TableEditorProps) {
  const t = useTranslations("thesisEditor.tools")
  const tCommon = useTranslations("common")
  const [internalOpen, setInternalOpen] = useState(false)
  const [numRows, setNumRows] = useState(3)
  const [numCols, setNumCols] = useState(3)
  const [tableData, setTableData] = useState<TableData>({
    headers: [t("headerN", { n: 1 }), t("headerN", { n: 2 }), t("headerN", { n: 3 })],
    rows: [
      [t("cellN", { n: 1 }), t("cellN", { n: 2 }), t("cellN", { n: 3 })],
      [t("cellN", { n: 4 }), t("cellN", { n: 5 }), t("cellN", { n: 6 })],
    ],
    alignments: ["left", "left", "left"],
  })
  const [caption, setCaption] = useState(t("tableCaptionDefault"))
  const [label, setLabel] = useState("table-1")

  // Use controlled open state if provided, otherwise use internal state
  const open = controlledOpen ?? internalOpen
  const setOpen = onOpenChange ?? setInternalOpen

  const initializeTable = () => {
    const headers = Array(numCols)
      .fill("")
      .map((_, i) => t("headerN", { n: i + 1 }))
    const rows = Array(numRows - 1)
      .fill("")
      .map((_, rowIndex) =>
        Array(numCols)
          .fill("")
          .map((_, colIndex) => t("cellN", { n: rowIndex * numCols + colIndex + 1 }))
      )
    const alignments: Alignment[] = Array(numCols)
      .fill(0)
      .map(() => "left" as Alignment)

    setTableData({ headers, rows, alignments })
  }

  const updateHeader = (index: number, value: string) => {
    const newHeaders = [...tableData.headers]
    newHeaders[index] = value
    setTableData({ ...tableData, headers: newHeaders })
  }

  const updateCell = (rowIndex: number, colIndex: number, value: string) => {
    const newRows = [...tableData.rows]
    newRows[rowIndex][colIndex] = value
    setTableData({ ...tableData, rows: newRows })
  }

  const updateAlignment = (index: number, alignment: Alignment) => {
    const newAlignments = [...tableData.alignments]
    newAlignments[index] = alignment
    setTableData({ ...tableData, alignments: newAlignments })
  }

  const addRow = () => {
    const newRow = Array(tableData.headers.length).fill("")
    setTableData({
      ...tableData,
      rows: [...tableData.rows, newRow],
    })
  }

  const removeRow = (index: number) => {
    if (tableData.rows.length <= 1) return
    const newRows = [...tableData.rows]
    newRows.splice(index, 1)
    setTableData({ ...tableData, rows: newRows })
  }

  const addColumn = () => {
    const newHeaders = [...tableData.headers, `Header ${tableData.headers.length + 1}`]
    const newRows = tableData.rows.map((row) => [...row, ""])
    const newAlignments = [...tableData.alignments, "left"] as Alignment[]
    setTableData({
      headers: newHeaders,
      rows: newRows,
      alignments: newAlignments,
    })
  }

  const removeColumn = (index: number) => {
    if (tableData.headers.length <= 1) return
    const newHeaders = [...tableData.headers]
    newHeaders.splice(index, 1)

    const newRows = tableData.rows.map((row) => {
      const newRow = [...row]
      newRow.splice(index, 1)
      return newRow
    })

    const newAlignments = [...tableData.alignments] as Alignment[]
    newAlignments.splice(index, 1)

    setTableData({
      headers: newHeaders,
      rows: newRows,
      alignments: newAlignments,
    })
  }

  const generateMarkdown = () => {
    // Generate header row
    let markdown = `| ${tableData.headers.join(" | ")} |\n`

    // Generate separator row with alignments
    markdown += `| ${tableData.alignments
      .map((align) => {
        if (align === "left") return ":---"
        if (align === "center") return ":---:"
        return "---:"
      })
      .join(" | ")} |\n`

    // Generate data rows
    tableData.rows.forEach((row) => {
      markdown += `| ${row.join(" | ")} |\n`
    })

    return markdown
  }

  const handleInsert = () => {
    const tableMarkdown = generateMarkdown()
    const captionLine = caption.trim()
      ? `\n: ${caption.trim()} {#tbl:${label.trim() || "table"}}\n`
      : ""
    onInsert(tableMarkdown + captionLine)
    setOpen(false)
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(newOpen) => {
        setOpen(newOpen)
        if (newOpen) {
          initializeTable()
          setCaption(t("tableCaptionDefault"))
          setLabel("table-1")
        }
      }}
    >
      {/* Use custom trigger if provided, otherwise use default */}
      <DialogTrigger asChild>
        {trigger ?? (
          <Button className="h-8 w-8 p-0" size="sm" title={t("insertTable")} variant="ghost">
            <TableIcon className="h-4 w-4" />
            <span className="sr-only">{t("insertTable")}</span>
          </Button>
        )}
      </DialogTrigger>
      <DialogContent className="max-h-[80vh] overflow-y-auto sm:max-w-[700px]">
        <DialogHeader>
          <DialogTitle>{t("insertTable")}</DialogTitle>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="flex items-center gap-4">
            <div className="flex-1 space-y-2">
              <Label htmlFor="num-rows">{t("rowsLabel")}</Label>
              <Input
                id="num-rows"
                max="10"
                min="2"
                type="number"
                value={numRows}
                onChange={(e) => setNumRows(Number.parseInt(e.target.value, 10) || 2)}
              />
            </div>
            <div className="flex-1 space-y-2">
              <Label htmlFor="num-cols">{t("columnsLabel")}</Label>
              <Input
                id="num-cols"
                max="10"
                min="1"
                type="number"
                value={numCols}
                onChange={(e) => setNumCols(Number.parseInt(e.target.value, 10) || 1)}
              />
            </div>
            <Button className="mt-8" onClick={initializeTable}>
              {t("initialize")}
            </Button>
          </div>

          <div className="overflow-hidden rounded-md border">
            <div className="overflow-x-auto">
              <table className="w-full border-collapse">
                <thead>
                  <tr className="bg-muted/50">
                    <th className="border-r p-2" />
                    {tableData.headers.map((header, index) => (
                      <th key={index} className="border-r p-2">
                        <div className="flex flex-col gap-2">
                          <Input
                            className="text-center"
                            value={header}
                            onChange={(e) => updateHeader(index, e.target.value)}
                          />
                          <div className="flex justify-center gap-1">
                            <Button
                              size="icon"
                              variant="ghost"
                              className={cn(
                                "h-6 w-6",
                                tableData.alignments[index] === "left" && "bg-muted"
                              )}
                              onClick={() => updateAlignment(index, "left")}
                            >
                              <AlignLeft className="h-3 w-3" />
                            </Button>
                            <Button
                              size="icon"
                              variant="ghost"
                              className={cn(
                                "h-6 w-6",
                                tableData.alignments[index] === "center" && "bg-muted"
                              )}
                              onClick={() => updateAlignment(index, "center")}
                            >
                              <AlignCenter className="h-3 w-3" />
                            </Button>
                            <Button
                              size="icon"
                              variant="ghost"
                              className={cn(
                                "h-6 w-6",
                                tableData.alignments[index] === "right" && "bg-muted"
                              )}
                              onClick={() => updateAlignment(index, "right")}
                            >
                              <AlignRight className="h-3 w-3" />
                            </Button>
                          </div>
                          <Button
                            className="mx-auto h-6 w-6"
                            disabled={tableData.headers.length <= 1}
                            size="icon"
                            variant="ghost"
                            onClick={() => removeColumn(index)}
                          >
                            <Trash2 className="h-3 w-3" />
                          </Button>
                        </div>
                      </th>
                    ))}
                    <th className="w-10 p-2">
                      <Button size="icon" variant="ghost" onClick={addColumn}>
                        <Plus className="h-4 w-4" />
                      </Button>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {tableData.rows.map((row, rowIndex) => (
                    <tr
                      key={rowIndex}
                      className={rowIndex % 2 === 0 ? "bg-background" : "bg-muted/20"}
                    >
                      <td className="border-r p-2">
                        <Button
                          className="h-6 w-6"
                          disabled={tableData.rows.length <= 1}
                          size="icon"
                          variant="ghost"
                          onClick={() => removeRow(rowIndex)}
                        >
                          <Trash2 className="h-3 w-3" />
                        </Button>
                      </td>
                      {row.map((cell, colIndex) => (
                        <td key={colIndex} className="border-r p-2">
                          <Input
                            value={cell}
                            className={cn(
                              tableData.alignments[colIndex] === "center" && "text-center",
                              tableData.alignments[colIndex] === "right" && "text-right"
                            )}
                            onChange={(e) => updateCell(rowIndex, colIndex, e.target.value)}
                          />
                        </td>
                      ))}
                      <td className="p-2" />
                    </tr>
                  ))}
                  <tr>
                    <td className="p-2" colSpan={tableData.headers.length + 2}>
                      <Button className="w-full" variant="ghost" onClick={addRow}>
                        <Plus className="mr-2 h-4 w-4" />
                        {t("addRow")}
                      </Button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="table-caption">{t("captionLabel")}</Label>
              <Input
                id="table-caption"
                placeholder={t("tableCaptionDefault")}
                value={caption}
                onChange={(e) => setCaption(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="table-label">{t("labelLabel")}</Label>
              <div className="flex items-center gap-1">
                <span className="text-sm text-muted-foreground">tbl:</span>
                <Input
                  id="table-label"
                  placeholder="table-1"
                  value={label}
                  onChange={(e) => setLabel(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" onClick={() => setOpen(false)}>
              {tCommon("cancel")}
            </Button>
            <Button onClick={handleInsert}>{t("insertTable")}</Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
