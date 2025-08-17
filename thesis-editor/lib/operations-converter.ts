/**
 * 根據 operations 將 originalContent 轉換為 modified content
 */
import type { ContentModification } from "@/types/operations"

export function applyOperationsToContent(
  originalContent: string,
  operations: ContentModification[]
): string {
  let lines = originalContent.split("\n")

  for (const op of operations) {
    switch (op.op) {
      case "add": {
        // 找到 context 行，插入 new
        const contextLine = op.context?.trim() ?? ""
        let insertIdx = 0
        if (contextLine) {
          insertIdx = lines.findIndex((line, idx) => idx >= insertIdx && line.includes(contextLine))
          if (insertIdx === -1) insertIdx = lines.length - 1
        } else {
          insertIdx = lines.length - 1
        }
        const newLines = op.new ? op.new.split("\n") : []
        // 插入在 context 行之後
        lines = [...lines.slice(0, insertIdx + 1), ...newLines, ...lines.slice(insertIdx + 1)]
        break
      }
      case "replace": {
        // 找到 old，替換為 new
        const oldContent = op.old?.trim() ?? ""
        if (!oldContent) break
        const oldLines = op.old ? op.old.split("\n") : []
        const startIdx = lines.findIndex(line => line.includes(oldLines[0]?.trim()))
        if (startIdx === -1) break
        // 檢查 oldLines 是否完全 match
        let match = true
        for (let i = 0; i < oldLines.length; i++) {
          if ((lines[startIdx + i] ?? "").trim() !== oldLines[i].trim()) {
            match = false
            break
          }
        }
        if (!match) break
        const newLines = op.new ? op.new.split("\n") : []
        lines = [
          ...lines.slice(0, startIdx),
          ...newLines,
          ...lines.slice(startIdx + oldLines.length),
        ]
        break
      }
      case "delete": {
        // 找到 old，刪除
        const oldContent = op.old?.trim() ?? ""
        if (!oldContent) break
        const oldLines = op.old ? op.old.split("\n") : []
        const startIdx = lines.findIndex(line => line.includes(oldLines[0]?.trim()))
        if (startIdx === -1) break
        // 檢查 oldLines 是否完全 match
        let match = true
        for (let i = 0; i < oldLines.length; i++) {
          if ((lines[startIdx + i] ?? "").trim() !== oldLines[i].trim()) {
            match = false
            break
          }
        }
        if (!match) break
        lines = [...lines.slice(0, startIdx), ...lines.slice(startIdx + oldLines.length)]
        break
      }
      default:
        // unknown op type, skip
        break
    }
  }
  return lines.join("\n")
}

/**
 * Operations to Diff Parts conversion utilities
 */

import { v4 as uuidv4 } from "uuid"

import type { Line, Part } from "@/hooks/use-diff"
import { PartState, PartType } from "@/hooks/use-diff"

interface ConversionContext {
  originalLines: string[]
  parts: Part[]
  currentLineIndex: number
}

/**
 * 將 ContentModification operations 轉換成 Part[] 用於 diff 顯示
 */
export function convertOperationsToParts(
  originalText: string,
  operations: ContentModification[]
): Part[] {
  const context: ConversionContext = {
    originalLines: originalText.split("\n"),
    parts: [],
    currentLineIndex: 0,
  }

  for (const operation of operations) {
    processOperation(operation, context)
  }

  // 添加剩餘的未變更內容
  addRemainingUnchangedContent(context)

  return context.parts
}

/**
 * 處理單個 operation
 */
function processOperation(operation: ContentModification, context: ConversionContext): void {
  switch (operation.op) {
    case "add":
      processAddOperation(operation, context)
      break
    case "replace":
      processReplaceOperation(operation, context)
      break
    case "delete":
      processDeleteOperation(operation, context)
      break
    default:
      console.warn("Unknown operation type:", operation.op)
  }
}

/**
 * 處理新增操作
 */
function processAddOperation(operation: ContentModification, context: ConversionContext): void {
  const contextLine = operation.context?.trim() ?? ""
  const insertLineIndex =
    contextLine !== ""
      ? findLineIndex(contextLine, context.originalLines, context.currentLineIndex)
      : context.currentLineIndex

  if (insertLineIndex === -1) {
    return
  }

  addUnchangedContentBefore(insertLineIndex, context)

  if (operation.new !== null && operation.new !== "") {
    const newLines = operation.new.split("\n")
    context.parts.push(createAddedPart(newLines))
  }

  context.currentLineIndex = insertLineIndex + 1
}

/**
 * 處理替換操作
 */
function processReplaceOperation(operation: ContentModification, context: ConversionContext): void {
  const oldContent = operation.old?.trim() ?? ""
  if (oldContent === "") {
    return
  }

  const replaceLineIndex = findLineIndex(
    oldContent,
    context.originalLines,
    context.currentLineIndex
  )
  if (replaceLineIndex === -1) {
    return
  }

  addUnchangedContentBefore(replaceLineIndex, context)

  const oldLines = operation.old!.split("\n")
  context.parts.push(createRemovedPart(oldLines))

  if (operation.new !== null && operation.new !== "") {
    const newLines = operation.new.split("\n")
    context.parts.push(createAddedPart(newLines))
  }

  context.currentLineIndex = replaceLineIndex + oldLines.length
}

/**
 * 處理刪除操作
 */
function processDeleteOperation(operation: ContentModification, context: ConversionContext): void {
  const deleteContent = operation.old?.trim() ?? ""
  if (deleteContent === "") {
    return
  }

  const deleteLineIndex = findLineIndex(
    deleteContent,
    context.originalLines,
    context.currentLineIndex
  )
  if (deleteLineIndex === -1) {
    return
  }

  addUnchangedContentBefore(deleteLineIndex, context)

  const deletedLines = operation.old!.split("\n")
  context.parts.push(createRemovedPart(deletedLines))

  context.currentLineIndex = deleteLineIndex + deletedLines.length
}

/**
 * 添加指定位置之前的未變更內容
 */
function addUnchangedContentBefore(targetIndex: number, context: ConversionContext): void {
  if (targetIndex > context.currentLineIndex) {
    const unchangedLines = context.originalLines.slice(context.currentLineIndex, targetIndex)
    context.parts.push(createUnchangedPart(unchangedLines))
  }
}

/**
 * 添加剩餘的未變更內容
 */
function addRemainingUnchangedContent(context: ConversionContext): void {
  if (context.currentLineIndex < context.originalLines.length) {
    const remainingLines = context.originalLines.slice(context.currentLineIndex)
    context.parts.push(createUnchangedPart(remainingLines))
  }
}

/**
 * 尋找包含指定內容的行索引
 */
function findLineIndex(content: string, lines: string[], startIndex: number = 0): number {
  const trimmedContent = content.trim()
  for (let i = startIndex; i < lines.length; i++) {
    const line = lines.at(i)
    if (line !== undefined && line !== "" && line.includes(trimmedContent)) {
      return i
    }
  }
  return -1
}

/**
 * 創建未變更的 Part
 */
const createUnchangedPart = (lines: string[]): Part => ({
  id: uuidv4(),
  type: PartType.Unchanged,
  state: PartState.Applied,
  lines: createLinesFromContent(lines),
})

/**
 * 創建新增的 Part
 */
const createAddedPart = (lines: string[]): Part => ({
  id: uuidv4(),
  type: PartType.Added,
  state: PartState.Pending,
  lines: createLinesFromContent(lines),
})

/**
 * 創建移除的 Part
 */
const createRemovedPart = (lines: string[]): Part => ({
  id: uuidv4(),
  type: PartType.Removed,
  state: PartState.Pending,
  lines: createLinesFromContent(lines),
})

/**
 * 從字串陣列創建 Line 物件陣列
 */
const createLinesFromContent = (lines: string[]): Line[] =>
  lines.map(content => ({
    id: uuidv4(),
    lineNumber: 0, // 行號將在後續計算
    content,
  }))
