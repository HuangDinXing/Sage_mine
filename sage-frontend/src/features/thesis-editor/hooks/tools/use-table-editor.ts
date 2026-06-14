"use client"

import { useCallback, useState } from "react"

import { useTranslations } from "next-intl"

import { buildTableSnippet } from "@/features/thesis-editor/lib/table-markdown"
import type { Alignment, TableData } from "@/features/thesis-editor/lib/table-markdown"

const MIN_ROWS = 2
const MIN_COLS = 1
const DEFAULT_DIMENSION = 3

const buildInitialData = (
  rowCount: number,
  colCount: number,
  t: ReturnType<typeof useTranslations>
): TableData => {
  const headers = Array.from({ length: colCount }, (_, i) => t("headerN", { n: i + 1 }))
  const rows = Array.from({ length: rowCount - 1 }, (_, rowIndex) =>
    Array.from({ length: colCount }, (_cell, colIndex) =>
      t("cellN", { n: rowIndex * colCount + colIndex + 1 })
    )
  )
  const alignments: Alignment[] = Array.from({ length: colCount }, () => "left")
  return { headers, rows, alignments }
}

const setCellValue = (
  rows: string[][],
  rowIndex: number,
  colIndex: number,
  value: string
): string[][] =>
  rows.map((row, r) =>
    r === rowIndex ? row.map((cell, c) => (c === colIndex ? value : cell)) : row
  )

const dropColumn = (rows: string[][], index: number): string[][] =>
  rows.map((row) => row.filter((_, i) => i !== index))

export const useTableEditor = (onInsert: (markdown: string) => void, close: () => void) => {
  const t = useTranslations("thesisEditor.tools")

  const [numRows, setNumRows] = useState(DEFAULT_DIMENSION)
  const [numCols, setNumCols] = useState(DEFAULT_DIMENSION)
  const [tableData, setTableData] = useState<TableData>(() =>
    buildInitialData(DEFAULT_DIMENSION, DEFAULT_DIMENSION, t)
  )
  const [caption, setCaption] = useState(t("tableCaptionDefault"))
  const [label, setLabel] = useState("table-1")

  const initializeTable = useCallback(() => {
    setTableData(buildInitialData(numRows, numCols, t))
  }, [numRows, numCols, t])

  const resetForInsert = useCallback(() => {
    initializeTable()
    setCaption(t("tableCaptionDefault"))
    setLabel("table-1")
  }, [initializeTable, t])

  const updateHeader = useCallback((index: number, value: string) => {
    setTableData((prev) => ({
      ...prev,
      headers: prev.headers.map((header, i) => (i === index ? value : header)),
    }))
  }, [])

  const updateCell = useCallback((rowIndex: number, colIndex: number, value: string) => {
    setTableData((prev) => ({ ...prev, rows: setCellValue(prev.rows, rowIndex, colIndex, value) }))
  }, [])

  const updateAlignment = useCallback((index: number, alignment: Alignment) => {
    setTableData((prev) => ({
      ...prev,
      alignments: prev.alignments.map((current, i) => (i === index ? alignment : current)),
    }))
  }, [])

  const addRow = useCallback(() => {
    setTableData((prev) => ({
      ...prev,
      rows: [...prev.rows, Array.from({ length: prev.headers.length }, () => "")],
    }))
  }, [])

  const removeRow = useCallback((index: number) => {
    setTableData((prev) => {
      if (prev.rows.length <= 1) return prev
      return { ...prev, rows: prev.rows.filter((_, i) => i !== index) }
    })
  }, [])

  const addColumn = useCallback(() => {
    setTableData((prev) => ({
      headers: [...prev.headers, t("headerN", { n: prev.headers.length + 1 })],
      rows: prev.rows.map((row) => [...row, ""]),
      alignments: [...prev.alignments, "left"],
    }))
  }, [t])

  const removeColumn = useCallback((index: number) => {
    setTableData((prev) => {
      if (prev.headers.length <= 1) return prev
      return {
        headers: prev.headers.filter((_, i) => i !== index),
        rows: dropColumn(prev.rows, index),
        alignments: prev.alignments.filter((_, i) => i !== index),
      }
    })
  }, [])

  const insert = useCallback(() => {
    onInsert(buildTableSnippet(tableData, caption, label))
    close()
  }, [onInsert, close, tableData, caption, label])

  return {
    numRows,
    setNumRows,
    numCols,
    setNumCols,
    tableData,
    caption,
    setCaption,
    label,
    setLabel,
    initializeTable,
    resetForInsert,
    updateHeader,
    updateCell,
    updateAlignment,
    addRow,
    removeRow,
    addColumn,
    removeColumn,
    insert,
  }
}

export { MIN_ROWS, MIN_COLS }
