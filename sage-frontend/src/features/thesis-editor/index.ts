// thesis-editor feature 公開 API(輕量跨 feature 介面)。
// 重量級的 <ThesisEditor> 由編輯器路由頁經 "@/features/thesis-editor/components"
// 取用,避免把整個編輯器元件樹打包進首頁 / 側邊欄等共用 chunk。
export { useThesisApi } from "./hooks/thesis/use-thesis-api"
export { useThesisId } from "./hooks/thesis/use-thesis-id"
export { useEditorTabs } from "./hooks/thesis/use-editor-tabs"
export { useValidationStore } from "./store"
export type { EditorPane } from "./components/types"
