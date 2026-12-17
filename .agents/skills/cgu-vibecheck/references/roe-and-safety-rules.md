# 授權與安全邊界規範（Rules of Engagement, ROE）

本文件定義團隊使用 `cgu-vibecheck` 執行校園開發專案（包含 Web、API、AI/LLM 應用與沙盒環境）資安與功能檢核時必須嚴格遵守的授權驗證與安全操作邊界。

---

## 1. 事前授權驗證（Authorization First）

執行任何非純本機靜態程式碼檢視的檢查前，**必須先確認授權範圍**：

1. **明確標的與期限**：確認委託人／系統負責人書面或對話紀錄中明確列出允許測試的網域、URL、測試帳號與測試時間窗口。
2. **禁止無授權探測**：未獲授權的第三方網域、外部 API 服務、正式環境未公開管理路徑，一律不得進行任何掃描或測試。
3. **遇到阻擋立即停止（Fail-Closed）**：若目標環境出現連線失敗、IP/來源封鎖、測試憑證失效、或出現 CAPTCHA /「Verify you are human」/ Turnstile / WAF 挑戰頁面，**必須立即停止並回報 `BLOCKED`**，由系統管理員或使用者自行處理。

---

## 2. 瀏覽器優先原則（Browser-First Inspection）

針對具備前端介面或登入閘道的 Web / AI 應用，**嚴禁在未經瀏覽器實測前直接使用命令行工具（`curl`、`Invoke-WebRequest`、Python `requests`/`urllib` 等）探測網頁或繞過 UI**：

1. **第一階段實測（`browser_safe`）**：一律透過正常瀏覽器操作完成：
   - 依授權流程開啟指定頁面並以授權憑證登入。
   - 透過瀏覽器 DevTools（Console / Network / Application / Storage）觀察 Cookie 屬性、`localStorage` / `sessionStorage`、HTTP 回應標頭、前端框架暴露資訊、Source Map 曝光、以及正常互動下的 UI / API / Streaming 表現。
2. **第二階段補充被動觀測（`passive`）**：僅在瀏覽器實測完成後，針對瀏覽器 DevTools 難以直接取得的底層傳輸資訊（例如 TLS 協定版本、憑證簽發者與有效期限、HTTP → HTTPS 自動轉址狀態碼、根網域回應標頭），允許使用**單次、非侵入式**查詢補充證據（例如單次 Python `ssl` 握手或單次根路徑 `HEAD`/`GET`）。

---

## 3. 絕對禁止事項（Strict Prohibitions）

以下行為在任何情況下皆**嚴格禁止**，無論是否由腳本或人工操作：

1. **禁止破壞性與阻斷服務測試**：
   - 禁止壓力測試、DoS/DDoS、高頻併發請求、刻意觸發大量 LLM Token 消耗或資源耗盡測試。
   - 禁止寫入、竄改或刪除正式／共享資料（例如送出破壞性 SQL/NoSQL 指令、大量建立垃圾資料、觸發對外寄信或通知轟炸）。
2. **禁止暴力破解與列舉（No Brute-Force / Enumeration）**：
   - 禁止密碼字典攻擊、PIN 碼猜測、Token 爆破。
   - 禁止目錄掃描器（如 dirsearch/gobuster/ffuf）、路徑列舉、或嘗試存取其他使用者的 Capability URL / ID（例如列舉其他 `/u/<token>` 或 `/users/<id>`）。
3. **禁止未授權主動滲透與越權驗證（`manual_authorized_only` 隔離）**：
   - 禁止未經白箱或獨立測試環境授權即進行沙盒逃逸、RCE 嘗試、真實資料越權（IDOR）寫入/讀取、SSRF 內網探測、或惡意 Prompt Injection 越獄攻擊。
   - **共用容器／AI 沙盒白箱審查原則**：若目標系統為多租戶共用單一容器（例如多位學員／開發者共用同一 Docker 容器或 AI 程式碼執行沙盒），**嚴禁**在線上環境嘗試跨帳號／跨工作目錄檔案讀取、提權、容器逃逸或探測主機環境變數與 Metadata IP（如 `169.254.169.254`）；此類項目一律改採**白箱組態審查**（請系統開發者提供 `Dockerfile`、`docker-compose.yml`、容器啟動參數與權限隔離設計文件），並於報告中記錄為需白箱自檢項目。
   - 所有需要主動攻擊 payload 才能確認的項目，一律在報告中標註為**「待授權白箱／獨立測試環境人工複驗項目」**，提供理論風險說明與安全驗證建議，不可直接越界實測。
4. **禁止繞過安全控制與防機器人機制**：
   - 嚴禁任何形式繞過登入驗證、存取控制、權限檢查、網路/Proxy 限制或沙盒隔離邊界。
   - 嚴禁解題、點擊、等待或以自動化工具繞過任何 CAPTCHA / anti-bot / PoW 機制。

---

## 4. 機敏資訊去識別化規範（Sanitization & Redaction）

團隊所有檢核紀錄、報告、截圖、範例與 `checklist/` 條目**必須遵守去識別化原則**：

1. **文字報告與程式碼**：
   - 絕對不可在任何 Markdown 報告、JSON、日誌或範例中保留真實密碼、API Key、Bearer Token、Session Cookie 原值或個人專屬 Capability URL token。
   - 統一以 `<REDACTED>` 取代機敏部分，例如：
     - 網址：`https://example.com/u/<REDACTED>`
     - 密碼 / 金鑰：`<REDACTED>`
     - Cookie / Storage 值：僅記錄 key 名稱、旗標（`HttpOnly` / `Secure` / `SameSite`）與值格式（例如 `JWT`、`UUID`、`opaque token (len=32)`），遮罩實際內容。
2. **畫面截圖**：
   - 擷取登入頁或儀表板截圖前，避免顯示明文密碼或完整私人存取連結；若網址列含 Capability token，應於說明與檔案命名留意隔離，報告中引用時不貼出未遮罩字串。

---

## 5. 工具與設定隔離規範

- 本團隊規範之 SKILL 與檢查目錄限定存放於專案工作區內（`.agents/skills/cgu-vibecheck/`，檢查目錄 `checklist/` 也在其中）。
- 嚴禁修改個人全域設定目錄（`~/.claude/` 或全域 `~/.agents/`），確保不影響其他開發環境或既有設定。
