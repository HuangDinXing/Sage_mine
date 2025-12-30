/**
 * Content modification operation types for thesis optimization
 */

export interface ContentModification {
  /** 操作類型：'add'（新增）、'replace'（取代）或 'delete'（刪除） */
  op: "add" | "replace" | "delete"

  /** 對於 'add' 操作，這是新文本插入位置之前的那段原文，用於定位 */
  context: string | null

  /** 要被取代或刪除的原始文本 */
  old: string | null

  /** 要新增或用於取代的文本 */
  new: string | null
}

export interface OperationsNotification {
  operations: ContentModification[]
}
