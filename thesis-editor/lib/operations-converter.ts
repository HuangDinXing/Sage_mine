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
