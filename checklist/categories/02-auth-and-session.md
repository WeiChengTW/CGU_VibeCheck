# 02 身分鑑別與工作階段管理 (`02-auth-and-session`)

- **分類前綴**：`SEC-AUTH-xxx`
- **主要標準對照**：OWASP Top 10:2025 (A04/A07)、OWASP ASVS v5.0.0 (V3/V6/V7)、OWASP WSTG v4.2 (WSTG-ATHN/SESS/CLNT)、OWASP API Security Top 10:2023 (API2)、數位發展部資通安全署《資通系統防護基準》
- **去識別化警告**：檢查 Cookie、Storage 或 URL 結構時，**嚴禁**將真實密碼、完整 Session ID 或個人 URL token 寫入報告或檔案，一律以 `<REDACTED>` 遮罩。

---

## SEC-AUTH-001：Capability URL 與路徑／查詢字串憑證外洩風險
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`, `general`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V7、WSTG-ATHN-02
- **檢查細節**：
  1. 檢查登入入口及登入後頁面網址列，是否將長期存取識別碼或個人 token 直接置於 URL 路徑（如 `/u/<REDACTED>`）或 Query String。
  2. 確認頁面若載入外部資源或連結，是否可能透過 `Referer` 標頭、瀏覽器歷史紀錄、截圖分享或代理伺服器存取日誌外洩該 URL。
- **判定基準**：
  - **通過**：長期憑證不出現於 URL；若因便利性使用一次性邀請連結，應於首次存取交換為 HttpOnly Cookie 並立即導向至不含憑證之乾淨網址。
  - **未通過**：整個會話期間網址列持續暴露長期可存取的 Capability Token，或伺服器存取日誌會長期留存該憑證路徑。
- **修正建議**：將認證憑證移至 `HttpOnly` Cookie 或 Authorization Header；若保留分享連結機制，應改採單次短效交換碼並配合 `Referrer-Policy: no-referrer`。

## SEC-AUTH-002：共用固定密碼或無個人歸屬之閘道認證風險
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V6、MODA 資通系統防護基準-身分鑑別
- **檢查細節**：
  1. 檢視登入介面是否僅要求輸入單一通行密碼而沒有使用者帳號識別、個人憑證或 OIDC/SSO 身分整合。
  2. 觀察登入後介面是否缺乏個人帳號識別與獨立權限撤銷途徑。
- **判定基準**：
  - **通過**：具備獨立個人帳號機制，可追蹤操作歸屬並單獨撤銷或變更憑證。
  - **未通過**：依賴多人間共用單一靜態密碼作為主要存取控制，一旦外洩須全面更換且無法區分行為主體。
- **修正建議**：導入個人帳號密碼驗證或整合組織/校園 SSO（OIDC/SAML），並支援個別帳號生命週期管理。

## SEC-AUTH-003：Session Cookie 安全屬性（HttpOnly / Secure / SameSite）
- **預設嚴重度**：High ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V3、WSTG-SESS-02
- **檢查細節**：
  1. 於 DevTools Network 檢視登入後端回應的 `Set-Cookie` 標頭，確認是否具備 `HttpOnly`、`Secure` 與 `SameSite` 屬性。
  2. 於 DevTools Console 執行 `document.cookie`，檢視是否可讀取到任何認證或 Session 識別值（注意只記錄鍵名與屬性，切勿記錄真實值）。
- **判定基準**：
  - **通過**：認證 Cookie 皆有 `HttpOnly`、`Secure` 與適當 `SameSite=Lax/Strict`，`document.cookie` 無法取得認證憑證。
  - **未通過**：缺乏 `HttpOnly` 導致 JS 可存取 Session Cookie，或缺乏 `Secure`/`SameSite`。
- **修正建議**：於後端 Cookie 設定強制加上 `HttpOnly; Secure; SameSite=Lax`（或視場景採 `Strict`）並使用 `__Host-` 前綴強化保護。

## SEC-AUTH-004：前端 Storage（localStorage / sessionStorage）機敏資料留存
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `llm`
- **標準對照**：OWASP Top 10:2025 A04、ASVS v5.0.0 V7、WSTG-CLNT-12
- **檢查細節**：
  1. 透過瀏覽器 DevTools Application 面板檢查 `localStorage` 與 `sessionStorage` 之儲存鍵名與資料型態（遮罩真實值）。
  2. 確認是否存放明文密碼、長效 JWT/API Key、對話機敏設定或未遮罩個人資料。
- **判定基準**：
  - **通過**：前端 Storage 僅保存非機敏介面偏好設定（如主題、摺疊狀態），不存放可重用認證憑證。
  - **未通過**：於 `localStorage` 或 `sessionStorage` 儲存明文密碼、長期 Token 或高敏感資料。
- **修正建議**：將認證憑證改以 `HttpOnly` Cookie 保管，避免前端腳本直接存取 Token；登出時主動清空暫存。

## SEC-AUTH-005：登入表單安全屬性與密碼提交方式
- **預設嚴重度**：Low ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP ASVS v5.0.0 V6、WSTG-ATHN-01
- **檢查細節**：
  1. 檢視登入表單密碼欄位 `<input>` 之 `type`、`name`、`autocomplete` 屬性。
  2. 正常送出登入時於 Network 確認密碼係透過 HTTPS POST Body 或安全請求送出，未經 GET Query 傳遞。
- **判定基準**：
  - **通過**：密碼欄使用 `type="password"`、標準 `autocomplete`，且以 HTTPS POST 送出。
  - **未通過**：密碼欄位型態錯誤、關閉不當快取或透過 URL 參數傳送密碼。
- **修正建議**：設定 `type="password"` 與 `autocomplete="current-password"`，並強制採用 HTTPS POST 提交。

## SEC-AUTH-006：登出功能完整性與後端工作階段撤銷
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V7、WSTG-SESS-06
- **檢查細節**：
  1. 確認登入後介面提供清晰可見的登出按鈕或功能選項。
  2. 執行登出後觀察前端 Cookie/Storage 是否同步清理，且重新整理頁面後確已退回未登入狀態。
- **判定基準**：
  - **通過**：提供明確登出機制，執行後前後端工作階段即時失效且重整無法自動回登。
  - **未通過**：介面缺乏登出入口、或登出僅移除前端狀態而後端 Session 仍持續有效。
- **修正建議**：實作伺服器端工作階段銷毀 API，於登出時將 Session/Token 列入撤銷清單並清除前端 Cookie。

## SEC-AUTH-007：密碼政策與高風險操作多因子驗證（MFA）
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`, `general`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V6、MODA 資通系統防護基準-鑑別機制
- **檢查細節**：
  1. 檢視帳號註冊、重設或系統說明文件中所規範的密碼最小長度、複雜度或弱密碼阻擋政策。
  2. 確認管理員介面或敏感系統是否支援多因子驗證（MFA / Passkey / SSO MFA）。
- **判定基準**：
  - **通過**：符合 ASVS v5.0 密碼長度（>=12 字元或搭配 MFA >=8 字元）與弱密碼檢核建議，管理端具備 MFA。
  - **未通過**：允許極短或常見弱密碼，且管理功能缺乏 MFA 選項。
- **修正建議**：更新密碼強度政策並整合已知外洩密碼清單檢查，為管理權限強制啟用 MFA。

## SEC-AUTH-008：認證端點帳號鎖定與防暴力嘗試機制
- **預設嚴重度**：High ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V6、WSTG-ATHN-03
- **檢查細節**：
  1. **僅於白箱程式碼審查或獨立授權測試環境**檢查認證端點的失敗計數、速率限制與帳號鎖定邏輯。
  2. **嚴禁**對生產環境或未明確授權目標進行密碼猜測或連續失敗嘗試。
- **判定基準**：
  - **通過**：具備帳號與 IP 雙維度失敗限制、延遲冷卻或人工驗證機制並寫入安全日誌。
  - **未通過**：完全缺乏失敗次數控管與告警。
- **修正建議**：導入連續失敗鎖定／指數退避延遲策略與異常認證告警通知。

## SEC-AUTH-009：Token 效期控管與 JWT 簽章驗證強度
- **預設嚴重度**：High ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`api`, `web`
- **標準對照**：OWASP Top 10:2025 A07、ASVS v5.0.0 V7、API2:2023
- **檢查細節**：
  1. 於白箱審查確認 Access Token 與 Refresh Token 有效期限設定及撤銷機制。
  2. 檢視 JWT 驗證程式是否強制指定允許之非對稱/對稱簽章演算法白名單並核對 `exp`、`iss`、`aud`。
- **判定基準**：
  - **通過**：Access Token 採短效期、Refresh Token 支援輪替與撤銷，驗簽嚴格限定演算法。
  - **未通過**：Token 永不過期、缺乏撤銷機制或允許未核准演算法。
- **修正建議**：設定短效 Access Token（如 15 分鐘）、實作 Refresh Token Rotation，並於驗簽層鎖定明確演算法清單。

## SEC-AUTH-010：登入前入口頁面使用者 PII 暴露與未經驗證身分揭露檢核
- **預設嚴重度**：Medium ｜ **模式**：`browser_safe` ｜ **適用對象**：`web`
- **標準對照**：OWASP Top 10:2025 A01、ASVS v5.0.0 V6、MODA 資通系統防護基準-資料保護
- **檢查細節**：
  1. 開啟個人化或連結式登入頁面（如 `/u/<REDACTED>`）但尚未完成密碼或 MFA 驗證前，檢查 DOM、頁面標題及初始請求是否暴露真實姓名、學號、信箱或組織單位。
  2. 核對登入前頁面是否設定 `Referrer-Policy: no-referrer`，防止入口路徑在外部載入時外洩。
- **判定基準**：
  - **通過**：完成完整身分鑑別前，登入頁僅呈現通用驗證畫面，不揭露特定使用者個人識別資訊（PII）。
  - **未通過**：尚未驗證密碼即於登入畫面直接顯示該連結對應之個人姓名或敏感身分欄位。
- **修正建議**：將使用者姓名與帳號資訊延後至認證成功後方由受保護 API 取得；未驗證頁面維持通用提示並強制設定 `Referrer-Policy: no-referrer`。

## SEC-AUTH-011：雙軌免 SSO 旁路領取憑證防重複申請與 OAuth `return_to` 同源驗證
- **預設嚴重度**：High ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A01/A07、ASVS v5.0.0 V6、MODA 資通系統防護基準-身分鑑別
- **檢查細節（白箱程式碼審查）**：
  1. 審查免 SSO 推薦碼／圖形驗證碼發鑰機制，確認對申請者身分欄位進行正規化（統一大小寫、去除 Email `+alias` 與空白），並以資料庫唯一約束與原子交易鎖定防止重複領取。
  2. 審查登入導回參數（如 `login.php?return_to=...`）是否嚴格限制同源相對路徑或白名單網域，並檢查是否設置 `Referrer-Policy: no-referrer` 以免回呼 `nonce` 外洩。
- **判定基準**：
  - **通過**：無法透過身分欄位變體重複領取憑證，且 `return_to` 僅接受受驗證的同源路徑。
  - **未通過**：允許別名繞過領取限制，或未驗證 `return_to` 導致開放重導向／callback nonce 經 Referer 外洩。
- **修正建議**：對正規化身分欄位建立唯一索引並原子扣減額度；強制驗證 `return_to` 為單斜線同源路徑，並於所有認證頁面加上 `Referrer-Policy: no-referrer`。

## SEC-AUTH-012：密碼儲存雜湊演算法與加鹽強度
- **預設嚴重度**：High ｜ **模式**：`manual_authorized_only` ｜ **適用對象**：`web`, `api`
- **標準對照**：OWASP Top 10:2025 A04、OWASP ASVS v5.0.0 V6、OWASP Password Storage Cheat Sheet、MODA 資通系統防護基準-身分鑑別
- **說明**：AI 產生的自建登入常以 MD5、SHA1 或未加鹽 SHA256 儲存密碼，資料庫外洩後可被彩虹表或 GPU 快速還原；檢核密碼是否以專用慢速雜湊演算法儲存。
- **檢查細節**：
  1. 白箱搜尋密碼寫入與比對程式碼（`hashlib.md5`/`sha1`/`sha256`、`createHash`、明文比對 `==`），確認使用 argon2id、bcrypt 或 scrypt。
  2. 於本機或 staging 測試資料庫檢視 users 表密碼欄位格式（如 `$argon2id$`、`$2b$` 前綴），確認無明文或可逆加密。
- **判定基準**：所有密碼以 argon2id／bcrypt／scrypt（含個別鹽值與合理成本參數）儲存，或完全交由成熟身分提供者（SSO、Supabase Auth 等）管理。
- **修正建議**：改用 `argon2-cffi`／`bcrypt`／`passlib` 或 Node `argon2`／`bcrypt` 套件；舊雜湊於使用者下次登入時重新雜湊遷移；優先改用學校 SSO 或成熟 Auth 服務，避免自建。
