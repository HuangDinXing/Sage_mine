"use client"

import { useCallback, useState } from "react"

import { TableIcon } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { TableDimensionsForm } from "@/features/thesis-editor/components/tools/table-dimensions-form"
import { TableGridEditor } from "@/features/thesis-editor/components/tools/table-grid-editor"
import { useTableEditor } from "@/features/thesis-editor/hooks/tools/use-table-editor"

interface TableEditorProps {
  open?: boolean
  onOpenChange?: (open: boolean) => void
  trigger?: React.ReactNode
  onInsert: (tableMarkdown: string) => void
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

  const open = controlledOpen ?? internalOpen
  const setOpen = onOpenChange ?? setInternalOpen

  const close = useCallback(() => setOpen(false), [setOpen])
  const editor = useTableEditor(onInsert, close)
  const { resetForInsert } = editor

  const handleOpenChange = useCallback(
    (newOpen: boolean) => {
      setOpen(newOpen)
      if (newOpen) resetForInsert()
    },
    [setOpen, resetForInsert]
  )

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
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
          <DialogDescription>{t("insertTableDescription")}</DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <TableDimensionsForm
            numCols={editor.numCols}
            numRows={editor.numRows}
            onColsChange={editor.setNumCols}
            onInitialize={editor.initializeTable}
            onRowsChange={editor.setNumRows}
          />

          <TableGridEditor
            data={editor.tableData}
            onAddColumn={editor.addColumn}
            onAddRow={editor.addRow}
            onAlignmentChange={editor.updateAlignment}
            onCellChange={editor.updateCell}
            onHeaderChange={editor.updateHeader}
            onRemoveColumn={editor.removeColumn}
            onRemoveRow={editor.removeRow}
          />

          <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="table-caption">{t("captionLabel")}</Label>
              <Input
                id="table-caption"
                placeholder={t("tableCaptionDefault")}
                value={editor.caption}
                onChange={(e) => editor.setCaption(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="table-label">{t("labelLabel")}</Label>
              <div className="flex items-center gap-1">
                <span className="text-sm text-muted-foreground">tbl:</span>
                <Input
                  id="table-label"
                  placeholder="table-1"
                  value={editor.label}
                  onChange={(e) => editor.setLabel(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div className="mt-4 flex justify-end gap-2">
            <Button variant="outline" onClick={close}>
              {tCommon("cancel")}
            </Button>
            <Button onClick={editor.insert}>{t("insertTable")}</Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
