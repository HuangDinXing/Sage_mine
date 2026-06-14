// settings feature 公開 API。各設定頁的頁身(資料載入 + 表單)封裝在 feature 內,
// app 路由只負責組合;欄位元件、表單 hook、型別皆為 feature 內部實作。
export { SETTINGS_NAV_ITEMS } from "./config/nav"

export { GeneralSettings } from "./components/general/general-settings"
export { ProviderSettings } from "./components/provider/provider-settings"
export { RulesSettings } from "./components/rules/rules-settings"
export { AffiliationSettings } from "./components/affiliation/affiliation-settings"
