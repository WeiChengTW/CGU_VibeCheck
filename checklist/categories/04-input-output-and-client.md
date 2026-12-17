# 04 輸入驗證、輸出編碼與前端防護 (`04-input-output-and-client`)

- **分類前綴**：`SEC-INP-xxx`
- **主要標準對照**：OWASP Top 10:2025 (A01/A04/A05/A06/A08/A10)、OWASP ASVS v5.0.0 (V1/V3/V5/V13/V16)、OWASP WSTG v4.2 (WSTG-INPV/ERRH/CLNT/BUSL/SESS)
- **重點說明**：本分類特別納入 **OWASP Top 10:2025 新增項目 A10（Mishandling of Exceptional Conditions）**，檢視例外錯誤揭露與失敗預設狀態（Fail-Closed）。

---

## SEC-INP-001：跨站腳本攻擊（XSS）輸出編碼與安全 DOM 渲染
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A05、ASVS v5.0.0 V1、WSTG-INPV-01
- **檢查細節**：
  1. 透過正常介面互動輸入含一般符號與普通文字標籤範例，觀察輸出是否以純文字安全跳脫呈現。
  2. 檢視前端實作與 CSP 設定，確認未濫用未淨化 `innerHTML` / `dangerouslySetInnerHTML`。
- **判定基準**：
  - **通過**：所有動態資料輸出皆經適當上下文編碼或安全淨化，且 CSP 有效限縮腳本來源。
  - **未通過**：未經淨化直接將外部內容寫入 HTML DOM。
- **修正建議**：採用框架預設安全綁定，必要之富文本渲染應搭配 DOMPurify 等白名單淨化並啟用嚴格 CSP。

## SEC-INP-002：跨站請求偽造（CSRF）防護機制檢核
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A01、ASVS v5.0.0 V3、WSTG-SESS-05
- **檢查細節**：
  1. 觀察瀏覽器執行狀態變更操作時之 HTTP 方法與請求標頭（Anti-CSRF Token 或自訂安全標頭）。
  2. 確認所有改變伺服器狀態之操作皆不接受 GET 方法，且 Cookie 設定適當 `SameSite`。
- **判定基準**：
  - **通過**：狀態變更請求具備有效 CSRF Token 驗證或嚴格 `SameSite` + 自訂標頭雙重防護。
  - **未通過**：純依賴無 `SameSite` 保護的 Cookie 驗證且無 CSRF Token。
- **修正建議**：實作同步器 Token（Synchronizer Token）或嚴格 `SameSite=Lax/Strict` 搭配自訂非簡單請求標頭驗證。

## SEC-INP-003：注入防護（SQLi / NoSQLi / 命令注入）參數化檢核
- **預設嚴重度**：Critical ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`api`, `general`
- **標準對照**：OWASP Top 10:2025 A05、ASVS v5.0.0 V1、WSTG-INPV-05
- **檢查細節**：
  1. 於白箱程式碼審查檢核 SQL/NoSQL 查詢、模板渲染與系統外部指令呼叫是否全部參數化。
  2. 確認無字串格式化直接組裝資料庫查詢或開啟 Shell 解析外部輸入。
- **判定基準**：
  - **通過**：全面採用 Prepared Statements / ORM 參數綁定與安全程序呼叫 API。
  - **未通過**：存在字串拼接 SQL/命令呼叫且未經嚴格參數化。
- **修正建議**：改寫為參數化查詢與安全子程序陣列參數呼叫（`shell=False`），並對排序欄位採固定白名單對應。

## SEC-INP-004：錯誤處理與例外狀況安全揭露（OWASP A10:2025）
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`, `general`
- **標準對照**：OWASP Top 10:2025 A10、ASVS v5.0.0 V16、WSTG-ERRH-01
- **檢查細節**：
  1. 於正常操作或無害異常輸入（如空白表單、不存在路徑）下觀察前端與 API 錯誤回應。
  2. 確認未暴露 Stack Trace、資料庫錯誤訊息、伺服器本機目錄路徑或程式版本細節，並確認權限或系統異常時採 Fail-Closed。
- **判定基準**：
  - **通過**：錯誤回應統一且精簡，僅回傳使用者友善提示與追蹤 ID，異常時維持安全預設拒絕狀態。
  - **未通過**：直接吐出完整 Exception Stack Trace 或因錯誤導致未經授權即通過檢查（Fail-Open）。
- **修正建議**：建立全域例外處理中介層記錄詳細錯誤於受保護日誌，對外統一回傳安全錯誤碼，並確保所有安全檢查例外時預設拒絕。

## SEC-INP-005：檔案上傳類型、大小與隔離儲存驗證
- **預設嚴重度**：High ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A06、ASVS v5.0.0 V5、WSTG-BUSL-08
- **檢查細節**：
  1. 於白箱程式碼審查或授權測試環境檢核上傳功能是否同時檢查副檔名白名單、檔案簽章（Magic Bytes）與檔案大小上限。
  2. 確認檔案經隨機重新命名並存於非執行目錄或獨立物件儲存。
- **判定基準**：
  - **通過**：伺服器端強制格式與大小白名單驗證、安全隔離儲存且下載附帶安全標頭。
  - **未通過**：僅靠前端限制副檔名或直接存於網站可執行路徑下。
- **修正建議**：實作後端多層驗證、以 UUID 重新命名上傳檔案，並透過獨立網域及 `Content-Disposition: attachment` 提供下載。

## SEC-INP-006：前端原始碼與設定檔機敏資訊暴露檢核
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A04、ASVS v5.0.0 V13、WSTG-INFO-05
- **檢查細節**：
  1. 檢視 HTML 內嵌資料（如 `__NEXT_DATA__`）、公開設定 JSON 與前端 JS Bundle 中宣告的端點與參數。
  2. 確認不含未公開 API Secret、測試帳密或內部管理路徑。
- **判定基準**：
  - **通過**：前端程式碼僅含公開必要設定，無任何機敏憑證或內部秘密。
  - **未通過**：前端資源硬編碼第三方私密金鑰或內部環境憑證。
- **修正建議**：所有需私密憑證之 API 呼叫皆移由後端代理，並將公開與機敏環境變數嚴格前綴區隔。

## SEC-INP-007：第三方外部腳本完整性（SRI）與載入安全
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A08、ASVS v5.0.0 V3
- **檢查細節**：
  1. 於 DevTools 盤點所有載入之外部域名 JS 與 CSS 資源。
  2. 確認皆採 HTTPS 載入並具備 `integrity`（SRI）雜湊驗證與 `crossorigin` 屬性，或已自建託管於同源。
- **判定基準**：
  - **通過**：無不安全 HTTP 外部載入，所有外部 CDN 腳本/樣式皆具 SRI 驗證或同源打包託管。
  - **未通過**：引用未受 SRI 保護之外部 CDN 腳本，面臨供應鏈竄改風險。
- **修正建議**：優先於建置時打包同源託管，否則務必為外部資源標籤補齊 `integrity` 與 `crossorigin="anonymous"`。

## SEC-INP-008：開放重導向（Open Redirect）目標驗證
- **預設嚴重度**：Medium ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A01、ASVS v5.0.0 V1、WSTG-CLNT-04
- **檢查細節**：
  1. 於白箱審查或授權測試環境檢查登入導回、登出或跳轉連結參數（`next`、`redirect`、`returnUrl`）。
  2. 確認程式拒絕任意外部網域或通訊協定相對 URL（如 `//example.com`）。
- **判定基準**：
  - **通過**：僅接受白名單允許網域或明確驗證為站內單斜線相對路徑。
  - **未通過**：未經檢查即直接執行 `Location` 導向外部網址。
- **修正建議**：使用預定義跳轉鍵值對照表，或嚴格解析驗證 URL Host 屬於授權網域白名單。

## SEC-INP-009：點擊劫持（Clickjacking）與嵌入式框架防護
- **預設嚴重度**：Low ｜ **模式**：`passive` ｜ **適用對象**：`web`
- **標準對照**：ASVS v5.0.0 V3、WSTG-CLNT-09
- **檢查細節**：
  1. 檢視關鍵互動頁面回應標頭是否包含 `X-Frame-Options: DENY` 或 `SAMEORIGIN`。
  2. 核對 CSP `frame-ancestors` 指令是否明確限制不可被第三方站台嵌入。
- **判定基準**：
  - **通過**：具備完整 `frame-ancestors` 與 `X-Frame-Options` 防嵌入保護。
  - **未通過**：未設定任何防嵌入標頭。
- **修正建議**：於閘道或應用程式全域配置 `Content-Security-Policy: frame-ancestors 'none'` 及 `X-Frame-Options: DENY`。

## SEC-INP-010：動態抓取第三方內容注入 `srcdoc` Iframe 沙盒隔離與失敗降級安全檢核
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A05/A10、ASVS v5.0.0 V3
- **檢查細節**：
  1. 檢查動態載入外部 HTML 並寫入 `<iframe srcdoc>` 的元件屬性，確認未同時開啟 `allow-same-origin` 與 `allow-scripts`，且父頁面已配置嚴格 CSP。
  2. 檢查跨框架 `postMessage` 是否指定精確 `targetOrigin`（禁止使用 `'*'`）並驗證訊息來源，且當外部抓取失敗時**不可**退回無 `sandbox` 保護的直接 `<iframe src>`。
- **判定基準**：
  - **通過**：`srcdoc` 具備最小沙盒與父頁 CSP、`postMessage` 鎖定目標來源，且失敗時採 Fail-Closed 文字提示。
  - **未通過**：使用 `postMessage('*', ...)`、父頁缺乏 CSP 或失敗時退回無沙盒直接 iframe。
- **修正建議**：補齊父頁 CSP、將 `postMessage` 目標來源收緊至精確網域，並移除失敗時退回無沙盒直接嵌入的降級路徑。
