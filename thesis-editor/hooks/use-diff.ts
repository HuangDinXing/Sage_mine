"use client"

import { useMemo, useState } from "react"

import * as Diff from "diff"
import { v4 as uuidv4 } from "uuid"

export enum PartType {
  Unchanged,
  Removed,
  Added,
  Processed,
}

export enum PartState {
  Pending,
  Applied,
  Discarded,
}

export interface Line {
  id: string
  lineNumber: number
  content: string
}

export interface Part {
  id: string
  type: PartType
  state: PartState
  lines: Line[]
}

export interface DiffState {
  parts: Part[]
  pendingChanges: string[]
  appliedChanges: string[]
  discardedChanges: string[]
  hasChanges: boolean
  isComplete: boolean
  progress: number
}

/**
 * 統一的 Diff Hook，提供高效能的文本差異比較和狀態管理
 * 支援逐步應用/丟棄變更，並動態重新計算行號
 * 支援從 operations 或文本比較兩種模式創建 diff
 */
export function useDiff(
  originalText: string,
  newText: string | null = null,
  operationsParts: Part[] | null = null
): UseDiffReturn {
  // 計算基礎 diff 數據（僅在文本變化時重新計算）
  const baseDiffState = useMemo(() => {
    // 優先使用 operations 模式
    if (operationsParts !== null) {
      return createBaseDiffStateFromParts(operationsParts)
    }

    // 回退到文本比較模式
    if (newText !== null) {
      return computeBaseDiffState(originalText, newText)
    }

    return null
  }, [originalText, newText, operationsParts])

  // 變更狀態管理
  const [appliedChanges, setAppliedChanges] = useState<Set<string>>(new Set())
  const [discardedChanges, setDiscardedChanges] = useState<Set<string>>(new Set())

  // 動態計算最終狀態（包含行號重新計算）
  const state = useMemo(() => {
    if (baseDiffState == null) {
      return createEmptyState()
    }

    return computeFinalDiffState(baseDiffState, appliedChanges, discardedChanges)
  }, [baseDiffState, appliedChanges, discardedChanges])

  // 操作方法
  const actions = useMemo(() => {
    const createChangeHandler =
      (setter: React.Dispatch<React.SetStateAction<Set<string>>>) => (changePartId: string) => {
        setter(prev => {
          const next = new Set(prev)
          next.add(changePartId)
          return next
        })
      }

    return {
      applyChange: createChangeHandler(setAppliedChanges),
      discardChange: createChangeHandler(setDiscardedChanges),
      applyAll: () => {
        if (baseDiffState !== null) {
          setAppliedChanges(new Set(baseDiffState.allChanges))
          setDiscardedChanges(new Set())
        }
      },
      discardAll: () => {
        if (baseDiffState !== null) {
          setDiscardedChanges(new Set(baseDiffState.allChanges))
          setAppliedChanges(new Set())
        }
      },
      reset: () => {
        setAppliedChanges(new Set())
        setDiscardedChanges(new Set())
      },
      getCurrentText: () => reconstructTextFromState(state),
    }
  }, [baseDiffState, state, setAppliedChanges, setDiscardedChanges])

  return {
    state,
    actions,
  }
}

// 基礎 diff 計算結果結構
interface BaseDiffState {
  parts: Part[]
  allChanges: string[]
}

// Hook 返回的 actions 類型
export interface DiffActions {
  applyChange: (changePartId: string) => void
  discardChange: (changePartId: string) => void
  applyAll: () => void
  discardAll: () => void
  reset: () => void
  getCurrentText: () => string
}

// Hook 返回類型
export interface UseDiffReturn {
  state: DiffState
  actions: DiffActions
}

/**
 * 計算基礎 diff 數據，僅包含文本比較結果，不含狀態信息
 */
function computeBaseDiffState(originalText: string, newText: string): BaseDiffState {
  const lineDiffs = Diff.diffLines(originalText, newText, {
    newlineIsToken: false,
  })

  const parts: Part[] = []
  const allChanges: string[] = []

  for (const part of lineDiffs) {
    const partLines = extractNonEmptyLines(part.value)

    if (part.removed) {
      const { partId, diffPart } = createDiffPart(partLines, PartType.Removed)
      allChanges.push(partId)
      parts.push(diffPart)
    } else if (part.added) {
      const { partId, diffPart } = createDiffPart(partLines, PartType.Added)
      allChanges.push(partId)
      parts.push(diffPart)
    } else {
      const diffPart = createUnchangedPart(partLines)
      parts.push(diffPart)
    }
  }

  return {
    parts,
    allChanges,
  }
}

/**
 * 從 operations parts 創建基礎 diff 狀態
 */
function createBaseDiffStateFromParts(parts: Part[]): BaseDiffState {
  const allChanges: string[] = []

  for (const part of parts) {
    if (part.type === PartType.Added || part.type === PartType.Removed) {
      allChanges.push(part.id)
    }
  }

  return {
    parts,
    allChanges,
  }
}

/**
 * 提取非空行，過濾掉末尾的空行
 */
const extractNonEmptyLines = (value: string): string[] =>
  value
    .split("\n")
    .filter(
      (line, index, arr) => !(index === arr.length - 1 && line === "" && value.endsWith("\n"))
    )

/**
 * 創建變更類型的 diff part（Added 或 Removed）
 */
function createDiffPart(
  partLines: string[],
  type: PartType.Added | PartType.Removed
): { partId: string; diffPart: Part } {
  const partId = uuidv4()
  const lines: Line[] = partLines.map(createLineFromContent)

  return {
    partId,
    diffPart: {
      id: partId,
      type,
      state: PartState.Pending,
      lines,
    },
  }
}

/**
 * 創建未變更類型的 diff part
 */
function createUnchangedPart(partLines: string[]): Part {
  const lines: Line[] = partLines.map(createLineFromContent)

  return {
    id: uuidv4(),
    type: PartType.Unchanged,
    state: PartState.Applied,
    lines,
  }
}

/**
 * 從文本內容創建 Line 對象
 */
const createLineFromContent = (content: string): Line => ({
  id: uuidv4(),
  lineNumber: 0, // 行號將在狀態應用時動態計算
  content,
})

/**
 * 基於用戶變更選擇計算最終的 diff 狀態，包含行號重新計算和狀態整合
 */
function computeFinalDiffState(
  baseDiffData: BaseDiffState,
  appliedChanges: Set<string>,
  discardedChanges: Set<string>
): DiffState {
  const parts: Part[] = []
  let currentLineNumber = 1

  for (const part of baseDiffData.parts) {
    const { partState, shouldIncludeInLineCount } = determinePartStateAndVisibility(
      part,
      appliedChanges,
      discardedChanges
    )

    const updatedLines: Line[] = updateLineNumbers(
      part.lines,
      shouldIncludeInLineCount,
      currentLineNumber
    )

    // 更新當前行號
    if (shouldIncludeInLineCount) {
      currentLineNumber += part.lines.length
    }

    parts.push({
      id: part.id,
      type: part.type,
      state: partState,
      lines: updatedLines,
    })
  }

  return createDiffState(baseDiffData, appliedChanges, discardedChanges, parts)
}

/**
 * 確定 part 的狀態和是否應該計入行號
 */
function determinePartStateAndVisibility(
  basePart: Part,
  appliedChanges: Set<string>,
  discardedChanges: Set<string>
): { partState: PartState; shouldIncludeInLineCount: boolean } {
  if (basePart.type === PartType.Unchanged) {
    return {
      partState: PartState.Applied,
      shouldIncludeInLineCount: true,
    }
  }

  if (basePart.type === PartType.Added) {
    if (appliedChanges.has(basePart.id)) {
      return { partState: PartState.Applied, shouldIncludeInLineCount: true }
    }
    if (discardedChanges.has(basePart.id)) {
      return {
        partState: PartState.Discarded,
        shouldIncludeInLineCount: false,
      }
    }
    return { partState: PartState.Pending, shouldIncludeInLineCount: true }
  }

  if (basePart.type === PartType.Removed) {
    if (appliedChanges.has(basePart.id)) {
      return { partState: PartState.Applied, shouldIncludeInLineCount: false }
    }
    if (discardedChanges.has(basePart.id)) {
      return { partState: PartState.Discarded, shouldIncludeInLineCount: true }
    }
    return { partState: PartState.Pending, shouldIncludeInLineCount: false }
  }

  return { partState: PartState.Pending, shouldIncludeInLineCount: false }
}

/**
 * 更新行號
 */
const updateLineNumbers = (
  lines: Line[],
  shouldIncludeInLineCount: boolean,
  startLineNumber: number
): Line[] =>
  lines.map((line, index) => ({
    ...line,
    lineNumber: shouldIncludeInLineCount ? startLineNumber + index : 0,
  }))

/**
 * 創建最終的 DiffState 對象
 */
function createDiffState(
  baseDiffData: BaseDiffState,
  appliedChanges: Set<string>,
  discardedChanges: Set<string>,
  parts: Part[]
): DiffState {
  const pendingChanges = baseDiffData.allChanges.filter(
    id => !appliedChanges.has(id) && !discardedChanges.has(id)
  )

  const totalChanges = baseDiffData.allChanges.length
  const processedChanges = appliedChanges.size + discardedChanges.size

  return {
    parts,
    pendingChanges,
    appliedChanges: Array.from(appliedChanges),
    discardedChanges: Array.from(discardedChanges),
    hasChanges: totalChanges > 0,
    isComplete: pendingChanges.length === 0,
    progress: totalChanges > 0 ? (processedChanges / totalChanges) * 100 : 0,
  }
}

const createEmptyState = (): DiffState => ({
  parts: [],
  pendingChanges: [],
  appliedChanges: [],
  discardedChanges: [],
  hasChanges: false,
  isComplete: true,
  progress: 0,
})

/**
 * 根據當前狀態重建最終文本內容
 */
function reconstructTextFromState(state: DiffState): string {
  const includedParts = state.parts.filter(shouldIncludePartInText)

  return includedParts
    .flatMap(part => part.lines)
    .map(line => line.content)
    .join("\n")
}

/**
 * 判斷 part 是否應該包含在最終文本中
 */
const shouldIncludePartInText = (part: Part): boolean =>
  part.type === PartType.Unchanged ||
  (part.type === PartType.Added && part.state === PartState.Applied) ||
  (part.type === PartType.Removed && part.state === PartState.Discarded)
