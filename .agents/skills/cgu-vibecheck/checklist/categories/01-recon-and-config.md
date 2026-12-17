# 01 偵察、組態與傳輸安全 (`01-recon-and-config`)

- **分類前綴**：`SEC-CFG-xxx`
- **主要標準對照**：OWASP Top 10:2025 (A02/A04)、OWASP ASVS v5.0.0 (V3/V12/V13)、OWASP WSTG v4.2 (WSTG-CONF/INFO/CRYP)、數位發展部資通安全署《資通系統防護基準》
- **操作邊界**：本分類以被動觀察（`passive`）與瀏覽器安全檢視（`browser_safe`）為主；執行根網域單次 HTTP/TLS 檢查前，請依 ROE 規範於授權瀏覽器實測後再行補充查詢，嚴禁發起掃描器或大量列舉請求。

---

## SEC-CFG-001：TLS 協定版本與密碼套件安全性
- **預設嚴重度**：High ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`, `general`
- **標準對照**：OWASP Top 10:2025 A04、ASVS v5.0.0 V12、WSTG-CRYP-01、MODA 資通系統防護基準-傳輸加密
- **檢查細節**：
  1. 於瀏覽器實測完成後，透過單次非侵入式 TLS 握手查詢目標網域協商之協定版本與密碼套件。
  2. 確認僅接受 TLS 1.2 與 TLS 1.3，並未協商 SSLv3、TLS 1.0、TLS 1.1 或 RC4、3DES、CBC 弱套件。
- **判定基準**：
  - **通過**：僅支援 TLS 1.2/1.3、具備前向保密（ECDHE）且憑證鏈驗證無誤。
  - **未通過**：允許 TLS 1.0/1.1、使用弱加密演算法或憑證鏈不完整。
- **修正建議**：於反向代理（Nginx / Caddy / Cloudflare）停用 TLS 1.0/1.1 及弱加密套件，僅開放 TLS 1.2/1.3 並啟用現代 AEAD 套件。

## SEC-CFG-002：HTTP 強制重導向 HTTPS 與 HSTS 設定
- **預設嚴重度**：Medium ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A02、ASVS v5.0.0 V3、WSTG-CONF-07、MODA 資通系統防護基準-通訊安全
- **檢查細節**：
  1. 對根網域發起單次 HTTP（Port 80）請求，確認是否以 301 或 308 永久重導向至 HTTPS。
  2. 檢查 HTTPS 回應是否帶出 `Strict-Transport-Security` 標頭，且 `max-age` 達 31536000（一年）以上。
- **判定基準**：
  - **通過**：HTTP 自動轉址 HTTPS 且存在合規 HSTS 標頭。
  - **未通過**：HTTP 未強制轉址或缺少 HSTS 標頭。
- **修正建議**：設定 HTTP 301/308 全站導向 HTTPS，並加入 `Strict-Transport-Security: max-age=31536000; includeSubDomains`。

## SEC-CFG-003：核心 HTTP 安全回應標頭完整性
- **預設嚴重度**：Medium ｜ **模式**：`passive` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A02、ASVS v5.0.0 V3、WSTG-CONF-07
- **檢查細節**：
  1. 透過瀏覽器 DevTools Network 檢視主要文件回應之安全標頭：`Content-Security-Policy`、`X-Frame-Options`、`X-Content-Type-Options`、`Referrer-Policy`、`Permissions-Policy`。
  2. 特別檢視若應用程式網址含有識別路徑或機敏參數時，`Referrer-Policy` 是否設定為 `no-referrer` 或 `same-origin`。
- **判定基準**：
  - **通過**：關鍵安全標頭皆已正確配置且 CSP 未過度寬鬆（無任意 `*` 與不必要 `unsafe-inline`/`unsafe-eval`）。
  - **未通過**：缺少多項安全標頭，或於高風險介面未限制內嵌與 Referer 外洩。
- **修正建議**：於閘道或應用層統一注入安全回應標頭，並依據系統前端架構收緊 CSP 指令與 `Referrer-Policy`。

## SEC-CFG-004：伺服器與技術堆疊版本資訊揭露
- **預設嚴重度**：Low ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`, `general`
- **標準對照**：OWASP Top 10:2025 A02、WSTG-INFO-02
- **檢查細節**：
  1. 檢視回應標頭中的 `Server`、`X-Powered-By`、`X-AspNet-Version` 等欄位是否揭露精確軟體名稱與版本號。
  2. 檢視頁面 HTML 原始碼註解與 `<meta name="generator">` 標籤是否包含版本資訊。
- **判定基準**：
  - **通過**：隱藏或泛化伺服器標頭與版本註解。
  - **未通過**：明確回傳軟體及確切版號（如 `Nginx/1.18.0` 或 `Express`）。
- **修正建議**：停用 `X-Powered-By`，設定 `server_tokens off`（或由反向代理覆寫簡化標頭），移除 HTML 建置版本註解。

## SEC-CFG-005：前端 Source Map 與偵錯資產公開暴露
- **預設嚴重度**：Medium ｜ **模式**：`passive` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A02、ASVS v5.0.0 V13
- **檢查細節**：
  1. 觀察瀏覽器 DevTools Sources 與載入的 JS/CSS 結尾是否帶有 `//# sourceMappingURL=...`。
  2. 確認對應 `.map` 檔案是否可於公開網路直接下載取得原始碼結構與註解。
- **判定基準**：
  - **通過**：未公開附帶 `.map` 檔，或已於伺服器/CDN 阻擋外部存取。
  - **未通過**：生產環境可直接下載完整前端原始碼 Source Map。
- **修正建議**：於前端建置設定關閉公開 Source Map，或改用私有錯誤追蹤系統上傳 Hidden Source Map 並阻擋公網存取 `*.map`。

## SEC-CFG-006：目錄瀏覽與預設歡迎或測試頁面關閉
- **預設嚴重度**：Medium ｜ **模式**：`passive` ｜ **適用對象**：`web`, `general`
- **標準對照**：OWASP Top 10:2025 A02、WSTG-CONF-04
- **檢查細節**：
  1. 觀察正常訪問之根路徑與靜態資源路徑是否顯示目錄檔案索引（Index of /）。
  2. 確認未殘留網頁伺服器或框架預設歡迎頁、安裝精靈或測試範例頁。
- **判定基準**：
  - **通過**：目錄瀏覽關閉，僅呈現預期應用內容或一致的存取拒絕/導向。
  - **未通過**：公開顯示檔案清單或預設測試頁面。
- **修正建議**：關閉伺服器自動目錄索引功能，並在正式部署前移除預設範例與安裝頁面。

## SEC-CFG-007：不必要 HTTP 方法暴露檢核
- **預設嚴重度**：Low ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A02、WSTG-CONF-06
- **檢查細節**：
  1. 觀察瀏覽器正常預檢請求（Preflight `OPTIONS`）或單次合法查詢回傳之 `Allow`、`Access-Control-Allow-Methods` 標頭。
  2. 確認未宣告支援 `TRACE`、`TRACK` 等偵錯用方法。
- **判定基準**：
  - **通過**：僅開放業務必需之 HTTP 方法（如 GET/POST/PUT/DELETE/OPTIONS）。
  - **未通過**：允許 `TRACE` 或未控管危險動詞。
- **修正建議**：於反向代理與後端路由明確白名單限定允許的 HTTP 方法，停用 `TRACE`。

## SEC-CFG-008：生產環境偵錯模式關閉與組態分離
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`, `general`
- **標準對照**：OWASP Top 10:2025 A02、ASVS v5.0.0 V13、MODA 資通系統防護基準-組態管理
- **檢查細節**：
  1. 檢視頁面與 Console 是否出現框架開發模式提示（如 React DevTools warning、HMR WebSocket 嘗試連線、未壓縮偵錯錯誤）。
  2. 檢視公開設定檔或錯誤回應是否顯示開發機路徑、測試環境旗標。
- **判定基準**：
  - **通過**：以正式 Production 組態建置部署，無開發模式與除錯端點暴露。
  - **未通過**：生產環境開啟開發模式或暴露本機/偵錯旗標。
- **修正建議**：部署管線明確設定生產環境變數，移除開發熱重載與除錯面板組態。

## SEC-CFG-009：TLS 憑證主體網域一致性與有效期檢核
- **預設嚴重度**：Info ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP ASVS v5.0.0 V12、MODA 資通系統防護基準-憑證管理
- **檢查細節**：
  1. 檢視憑證發行者（Issuer）、主體替代名稱（SAN）及有效起始／到期日期。
  2. 確認網域完全涵蓋目標站台，且距離到期尚有足夠緩衝（建議大於 14–30 天）。
- **判定基準**：
  - **通過**：可信 CA 簽發、SAN 相符且效期正常。
  - **未通過**：憑證即將過期、使用自簽憑證或主體名稱不匹配。
- **修正建議**：設定自動化憑證續簽排程與到期告警通知。

## SEC-CFG-010：跨端點安全標頭一致性、反代重複輸出與第三方分析腳本 CSP 衝突檢核
- **預設嚴重度**：Medium ｜ **模式**：`passive` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A02、ASVS v5.0.0 V3、WSTG-CONF-07
- **檢查細節**：
  1. 分別檢視 HTML 文件、`/api/*` JSON 回應、SSE 串流端點及 404 錯誤頁面的回應標頭，確認是否全數一致套用安全標頭。
  2. 確認未因反向代理與應用層各自輸出導致標頭重複（例如 `X-Content-Type-Options: nosniff, nosniff`），並檢視 Console 是否出現 CDN 自動注入腳本（如 Cloudflare Beacon）遭 CSP 阻擋報錯。
- **判定基準**：
  - **通過**：全站各類端點均具一致且無重複之安全標頭，第三方分析腳本與 CSP 策略相容無阻擋錯誤。
  - **未通過**：API 或錯誤頁漏設 CSP、標頭出現重複疊加，或 CDN 注入腳本固定觸發 Console CSP 違規錯誤。
- **修正建議**：由單一閘道／反代層統一管理安全標頭並清除上游重複值，為 `/api/*` 補上 `Content-Security-Policy: default-src 'none'`，並調整或關閉與嚴格 CSP 衝突之 CDN 自動腳本注入。
