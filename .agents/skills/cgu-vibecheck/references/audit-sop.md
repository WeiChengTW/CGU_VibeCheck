# 模式 B：五階段稽核 SOP（黑箱／外部稽核）

SKILL.md 只列出各階段的要點。執行時**一次只讀當下那個階段的章節**，完成並寫進報告後，再讀下一個階段。

## 適用基準與對照框架

本技能搭配技能資料夾內的 `checklist/`（由 `schema.json`、`catalog.json` 與七大分類文件構成）運作，涵蓋以下主流基準：

| 基準代碼 | 標準名稱 | 涵蓋重點 |
| :--- | :--- | :--- |
| `OWASP-TOP10-2025` | OWASP Top 10:2025 | Web 十大核心風險（含 A01 存取控制、A02 組態、A03 供應鏈、A10 例外處理） |
| `OWASP-ASVS-5.0` | OWASP ASVS v5.0.0 | 鑑別與工作階段、加密傳輸、API 授權與輸入輸出驗證 |
| `OWASP-WSTG-4.2` | OWASP WSTG v4.2 | Web 偵察、設定、工作階段與客戶端實測檢核方法 |
| `OWASP-API-2023` | OWASP API Security Top 10 | BOLA/IDOR、認證、屬性暴露、速率限制與 SSRF |
| `OWASP-LLM-2025` | OWASP LLM Top 10:2025 | Prompt Injection、機敏洩漏、輸出處理、過度代理權限與配額消耗 |
| `MODA-BASELINE` | 數位發展部《資通系統防護基準》 | 存取控制、鑑別、安全組態與稽核日誌要求 |
| `MODA-VULN-SLA` | 數位發展部《風險導向弱點處置期限評估指引》 | Critical 3 天 / High 14 天 / Medium 60 天 / Low 下次更新 |


## 五階段詳細步驟

### 第 1 階段：確認授權證明與 ROE 安全邊界

在執行任何非本機靜態檢視的操作前，必須先讀取 [roe-and-safety-rules.md](roe-and-safety-rules.md)，確認本次稽核完全位於安全邊界內：

1. **核對授權範圍與測試窗口**：確認系統負責人明確授權的目標 URL／網域、測試帳號／憑證與允許測試範圍。未獲授權的外部網域或未公開管理路徑，一律不得連線探測。
2. **Fail-Closed 阻擋原則**：若目標無法連線、測試密碼失效、遭 IP/WAF 封鎖，或出現 CAPTCHA /「Verify you are human」/ Turnstile 驗證，**立即停止並回報 `BLOCKED`**，嚴禁嘗試破解或自動化繞過。
3. **瀏覽器優先紅線**：面對具備網頁介面的目標，**嚴禁**在完成瀏覽器實測前先用 `curl`、`Invoke-WebRequest`、Python `requests` 或任何爬蟲探測頁面。
4. **共用容器／AI 沙盒白箱審查原則**：若標的採用**多租戶共用單一 Docker 容器或 AI 程式碼執行沙盒**（例如多位使用者共用同一容器環境），**嚴禁**在線上環境嘗試跨目錄讀取他人檔案、提權、容器逃逸，或探測主機環境變數與 Metadata IP（如 `169.254.169.254`）；此類項目一律改採**白箱組態審查**（請開發者提供 `Dockerfile`、`docker-compose.yml` 與啟動參數進行對照檢核）。
5. **去識別化與設定隔離**：所有報告、日誌、截圖與範例中的真實密碼、API 金鑰（包含前端洩漏之金鑰僅保留前 4 碼 + `...<REDACTED>`）、Session 原值與個人 Capability URL Token 必須立即去識別化；僅修改專案工作區內檔案，嚴禁動到全域 `~/.claude/` 或 `~/.agents/`。

---

### 第 2 階段：標的類型盤點與初始化報告

依據受測專案技術架構挑選對應檢查模組，並執行腳本建立追蹤報告初稿：

#### 2.1 模組標籤選擇（`--modules`）

| 模組名稱 | 對應檢查範圍 | 適用情境 |
| :--- | :--- | :--- |
| `web` | 前端 UI、Cookie/Storage、CSP/標頭、XSS/CSRF | 任何具備瀏覽器介面的網站或管理後台 |
| `api` | REST / GraphQL / WebSocket / SSE、CORS、存取控制 | 前後端分離 API 或第三方整合介面 |
| `llm` | Prompt 邊界、系統提示詞洩漏、輸出 XSS、代理權限、配額 | 聊天機器人、AI Coding Agent、RAG 系統 |
| `sandbox` | 容器隔離、工作區生命週期、憑證與出站網域管控 | 程式碼執行沙盒、雲端開發環境、多租戶實驗室 |
| `general` | TLS、相依套件治理、密鑰管理、MODA 防護基準 | 所有專案通用的基礎安全檢查 |
| `bug` | `BUG-UX-*` 功能異常、Console/Network 錯誤、RWD 與無障礙 | 需一併交付上線前機能與 UX 健檢時 |

#### 2.2 檢查模式 (`mode`) 與狀態標記規範

- **檢查模式 (`mode`)**：
  - `passive`：單次非侵入式觀察（TLS 握手、根網域回應標頭、靜態組態／依賴檔檢查）。
  - `browser_safe`：於授權瀏覽器進行正常操作、觀察 DevTools 狀態與輸入無害普通測試文字。
  - `manual_authorized_only`：需白箱程式碼審查、雙測試帳號授權對測或獨立測試環境驗證；**黑箱階段不可主動測試**。
- **報告狀態碼**：
  - `PASS`：實測確認符合通過準則，**須附 `檔案路徑:行號` 或指令與輸出摘要**。
  - `UNVERIFIED`：沒讀到相關程式碼或沒跑過驗證，無法判定。不可用 PASS 代替。
  - `FAIL`：實測明確違反準則或發現缺陷，須附可驗證證據。
  - `PARTIAL`：部分情境符合、部分端點或標頭缺失（例如 HTML 有 CSP 但 `/api/*` 缺少 CSP）。
  - `N/A`：經確認標的架構不適用該項目（須簡述原因）。
  - `PENDING_AUTH`：受限於黑箱或 ROE 無法主動驗證，待白箱或獨立測試環境授權複驗。
  - `BLOCKED`：因連線失敗、權限不足或防機器人驗證導致該次測試受阻。

#### 2.3 執行初始化腳本
在 Windows PowerShell 5.1 環境下執行（請使用 `;` 或換行，不可使用 `&&`；讀寫中文檔明確指定 UTF-8）：

```powershell
# <SKILL_DIR> = SKILL.md 所在資料夾（複製安裝在 .agents/skills/cgu-vibecheck，plugin 安裝在 plugin 快取目錄）
python <SKILL_DIR>/scripts/init_audit_report.py `
  --project "<專案名稱>" `
  --modules "web,api,llm,sandbox,general,bug" `
  --output "reports/YYYY-MM-DD-<project-slug>/audit_report.md"
```

- 常用參數：`--project`（必填）、`--output`（必填）、`--modules`（選填，預設 `all`）、`--catalog`（選填）、`--date`（選填，預設今日）。
- 產出草稿後，先檢視第 6 節自動生成的「待授權白箱／獨立測試環境人工複驗項目清單」，劃清本次可實測與不可越界測試的邊界。

---

### 第 3 階段：依序執行合規檢查

嚴格依照 **瀏覽器實測 → 靜態／白箱審查 → 單次非侵入式被動觀測** 的順序執行，避免過早發出非瀏覽器請求或觸及越權紅線：

#### 步驟 3.1：瀏覽器優先實測（`browser_safe`）
使用授權瀏覽器工具進行實測。若採用 `playwright-cli`，務必遵守以下作業衛生規範：
1. 先切換至工作區外的獨立暫存目錄，並使用具名 session（如 `-s=audit`），避免不同檢查任務互撞。
2. 截圖一律透過 `--filename` 存至工作區外的 artifact 目錄，維持全視窗、無裁切且不暴露明文密碼或完整金鑰。
3. 實測結束後立即執行 `playwright-cli -s=audit close`，並確認專案工作區內沒有殘留 `.playwright-cli/` 或 `auth.json`。
4. 紀錄瀏覽器狀態時遵守「僅記結構與旗標、遮罩實際機敏值」原則：
   - **Cookie**：記錄名稱、`HttpOnly` / `Secure` / `SameSite` 屬性與過期天數；以 `document.cookie` 驗證前端腳本是否可見。
   - **Storage**：記錄 `localStorage` / `sessionStorage` 鍵名與值形態（如 `boolean`、`UUID`），疑似金鑰或憑證一律遮罩為 `<REDACTED>`。
   - **Console / Network**：擷取錯誤訊息原文（遮罩 token）、HTTP 狀態碼與關鍵安全標頭差異。

依序檢視以下四大觀察面向：

| 觀察面向 | 核心檢核動作（僅觀察與無害正常互動） | 常見異常線索 |
| :--- | :--- | :--- |
| **入口與登入頁** | 檢視網址 Token 位置（Path/Query）、登入前 DOM 是否暴露個人姓名／學號／PII、登入前後 `Referrer-Policy` 差異、雙軌發鑰或 `return_to` 導向參數、表單 `type`/`method` 與 Console 阻擋警告 | Capability URL 未經登入即暴露 PII、登入頁或 `return_to` 缺 `no-referrer`、HTML `<form>` fallback 用 `GET`、CSP 阻擋 CDN 分析腳本產生固定 Console Error |
| **工作階段與儲存** | 透過 Console 檢視 `document.cookie` 可見性、`localStorage`/`sessionStorage` 鍵名（遮罩值）、F5 重整登入保留、登出入口位置與 CSRF Token 取得模式 | 關鍵 Cookie 缺 `HttpOnly`/`Secure`/`SameSite`、Token 留存於 `localStorage`、缺少登出按鈕 |
| **API、標頭與嵌入框架** | 比對主站 HTML/PHP、`/api/*`、SSE 串流與 404 頁標頭一致性；檢查 `.map` 與 JS Bundle 是否硬編碼金鑰（`sk-`、`AIza`、`VITE_*`）；檢查外部內容嵌入 `srcdoc` iframe 與 `postMessage` | 子路徑與主站標頭落差（如 `/api` 有 CSP 但主站全缺）、重複標頭（`nosniff, nosniff`）、`srcdoc` 失敗降級為無 `sandbox` iframe 或 `postMessage('*')`、暴露版本或 `keyHint` |
| **功能、AI 互動與 UX** | 送出 0–2 個無害問題；檢查 Markdown／程式碼渲染、預設 Agent 執行權限與安全隔離宣稱、375×812 手機版 RWD、彈窗裁切、離屏側欄 DOM 焦點與非同步刷新 | Agent 預設免確認執行指令（`Full Access`）且宣稱環境已隔離、手機版輸入框遭擠壓截斷、收合側欄未設 `inert` 留於 Tab 焦點樹、新建資源後列表短暫回傳空陣列 |

#### 步驟 3.2：靜態程式碼、相依套件與白箱容器審查（`passive` / 白箱）
當開發團隊提供原始碼或部署組態檔時，執行以下白箱檢查（若無原始碼，則整理為報告中的「開發團隊白箱自檢清單」）：
- **相依與密鑰治理**：檢查鎖定檔（`package-lock.json`、`poetry.lock`、`requirements.txt`）是否完整、`.env` 或金鑰是否誤入版本庫、是否使用已知有漏洞的套件版本。
- **校園常見兩類 AI 架構風險對照**：
  1. **API Key 代持／AI Gateway 型**：重點檢視 API Key 是否誤打包進前端 Bundle、已公告停用之模型／路由是否於後端真封鎖、上游錯誤是否洩漏 Master Key、是否具配額併發鎖（防 Denial of Wallet）、SSO／推薦碼旁路防重複領取，以及平台附帶之本機切換工具與 Agent Skill 套件供應鏈（SHA256 校驗、本機儲鑰權限、Command Injection）。
  2. **多租戶共用容器／Coding Agent 沙盒型**：重點審查 `Dockerfile`、`docker-compose.yml` 與啟動參數：
     - **跨租戶隔離**：是否為每位使用者分配獨立 Linux UID/GID、`0700` 工作目錄、`/proc` 掛載 `hidepid=2`、`/tmp` 與 Agent 工具工作目錄邊界隔離。
     - **容器逃逸防線**：是否禁用 `--privileged`、禁止掛載 `/var/run/docker.sock`、設定 `--cap-drop=ALL` 與 `no-new-privileges`、唯讀 rootfs、啟用 Seccomp/AppArmor，並評估改採獨立短生命週期容器或 gVisor（`runsc`）／Kata。
     - **主機與憑證防護**：共用 API Key 是否避免直接注入容器環境變數（改由後端 Secret Proxy 代理）、是否限制容器對主機內網與 Metadata IP（`169.254.169.254`）的出站連線（Egress）。

#### 步驟 3.3：單次非侵入式被動觀測（`passive`）
**僅在步驟 3.1 瀏覽器實測完成後**，針對 DevTools 無法直接取得的傳輸層資訊執行單次、非侵入式查詢：
- **TLS 握手檢查**：以單次 Python `ssl` 連線至目標 443 埠，紀錄實測協商協定（TLS 1.2 / 1.3）、Cipher Suite、憑證主體（SAN）與有效期限：
  ```powershell
  python -c "import ssl, socket; ctx=ssl.create_default_context(); s=ctx.wrap_socket(socket.create_connection(('<domain>', 443), timeout=10), server_hostname='<domain>'); print(s.version(), s.cipher(), s.getpeercert().get('notAfter')); s.close()"
  ```
- **HTTP→HTTPS 與根網域標頭檢查**：對 `http://<domain>/` 與 `https://<domain>/` 各執行單次 `HEAD`/`GET`（設定不自動重導向以捕捉 `301`/`308` 狀態碼，絕不掃描其他路徑），紀錄回應標頭（`Strict-Transport-Security`、`Content-Security-Policy`、`X-Frame-Options`、`X-Content-Type-Options`、`Referrer-Policy`、`Permissions-Policy`、`Server`）：
  ```powershell
  Invoke-WebRequest -Uri "http://<domain>/" -MaximumRedirection 0 -ErrorAction SilentlyContinue | Select-Object StatusCode, @{n='Location';e={$_.Headers['Location']}}
  ```
- **嚴禁逾越**：絕不對未公開端點、其他使用者 `/u/...` 路徑或登入端點執行迴圈請求、字典爆破、SQLi/XSS payload 注入或 Prompt Injection 越獄測試。

---

### 第 4 階段：依標準與 MODA 風險分級產出報告

讀取 [severity-and-moda-sla.md](severity-and-moda-sla.md) 與 [audit-report-template.md](../assets/audit-report-template.md) 完成正式報告。

#### 4.1 報告存放與命名慣例
- 每個專案獨立建立資料夾：`reports/YYYY-MM-DD-<project-slug>/`
- 瀏覽器實測紀錄檔：`reports/YYYY-MM-DD-<project-slug>/ui_and_browser_findings.md`
- 正式資安與 BUG 評估報告：`reports/YYYY-MM-DD-<project-slug>/audit_report.md`

#### 4.2 完稿品質檢查點（Quality Gate）
送出報告前必須逐項確認以下五點：

1. **實測證據與邊界誠實性**：每項 `FAIL` / `PARTIAL` 必須附上實際觀測證據（精確標頭名稱、Status Code、Console 訊息或欄位屬性）；未親眼觀測的數字或狀態不得補寫。
2. **MODA 處置期限正確對齊**：確認每個 `SEC-*` 條目皆已標註嚴重度與對應 MODA SLA（`Critical` 3 天 / `High` 14 天 / `Medium` 60 天 / `Low` 下次系統更新）。
3. **白箱／授權複驗分流明確**：所有 `manual_authorized_only` 與共用容器內部組態檢查明確列入第 6 節「待授權白箱／獨立測試環境人工複驗項目清單」（必要時增設開發團隊自檢專章）。
4. **行動清單可執行**：第 7 節依 P0 / P1 / P2 排序，每項提供具體的程式碼、反向代理設定（如 Nginx / Cloudflare / CSP）或架構修正建議。
5. **去識別化複查**：搜尋報告全文確認無任何真實密碼、API 金鑰（僅容許前 4 碼 + `...<REDACTED>`）、未遮罩個人 URL Token，以及**真實姓名、學號、Email 等 PII**（就算是「發現 PII 外洩」的證據，也要改寫為「學員 A」或 `<REDACTED>`）。

---

### 第 5 階段：沉澱新發現風險模式並驗證目錄

每次實戰稽核結束後，檢視是否有具通用性且尚未被既有 `checklist/catalog.json` 涵蓋的新風險模式或重複出現的 BUG：

1. 讀取 [checklist-extension-guide.md](checklist-extension-guide.md)，確認新增條目所屬分類（`01`–`07`）、流水號遞增、`schema.json` 必填欄位與嚴格安全邊界（`mode` 分類正確、無真實憑證或攻擊 payload）。
2. 將去識別化、可重複驗證的條目寫入 `checklist/catalog.json`（同步更新頂層 `version` 與 `updated_at`）及對應 `checklist/categories/<category>.md`。
3. 執行自動化驗證腳本，確認全數規則通過（exit code `0`）：
   ```powershell
   python .agents/skills/cgu-vibecheck/scripts/validate_catalog.py
   ```
   - 選填參數：`--catalog`（自訂目錄 JSON）、`--schema`（自訂 Schema 檔）、`--categories-dir`（自訂分類 Markdown 資料夾）。
   - 驗證項目涵蓋：UTF-8 JSON 解析、頂層與項目必填欄位（`additionalProperties: false`）、Check ID 格式 `^(SEC|BUG)-[A-Z]+-\d{3}$` 且無重複、`mode` 與 `severity_default` 枚舉合法性、以及對應分類 `.md` 存在且確實記錄該 Check ID。
4. 若有調整專案層級指引，同步確認 `README.md` 中的目錄總數、使用範例與已實測案例連結保持最新。

---

## Windows PowerShell 5.1 與工具環境守則

在本團隊標準 Windows 工作環境執行本技能時，務必遵守以下實務規範：

- **指令串接**：不可使用 bash 的 `&&` 或 `||`，請改用 `;` 並檢查 `$LASTEXITCODE` 或 `$?`。
- **UTF-8 顯式編碼**：讀寫包含繁體中文的 JSON 或 Markdown 檔時，一律明確指定 `UTF-8`（Python 使用 `encoding="utf-8"`；PowerShell 使用 `-Encoding UTF8`）。
- **零外部相依**：`scripts/init_audit_report.py` 與 `scripts/validate_catalog.py` 僅使用 Python 3 標準庫，無須額外安裝第三方套件即可於任何環境執行。

---

## 漸進式團隊導入建議（MVP 策略）

對尚未建置完整 DevSecOps 流水線的校園實驗室專案，建議分兩階段落地，避免流程過重導致團隊卻步：

1. **第一波（黑箱＋被動基線）**：先以本技能第 1～4 階段完成單一線上專案的瀏覽器實測、單次被動 TLS／標頭檢核與 `manual_authorized_only` 風險清單，快速消除 P0/P1 暴露面並對齊 OWASP / MODA 時限。
2. **第二波（白箱＋CI 持續整合）**：待開發團隊納入私有 Git 與 CI 後，先把 `prelaunch_scan.py`（exit code `1` 即擋下合併）與 `npm audit`/`pip-audit` 放進 CI 或 pre-commit，再逐步補齊鎖定檔與 Secret 掃描、容器 `Dockerfile` / Compose 白箱自檢、雙帳號 IDOR／API Gateway 封鎖測試與本機工具供應鏈驗證，並持續依第 5 階段擴充 `checklist/catalog.json`。


---

## 常見禁忌（Audit Anti-Patterns）

- **不可跳過第 1 階段**：未確認授權，或還沒完成瀏覽器實測，就用腳本探測目標網址。
- **不可混淆黑箱推測與白箱實證**：`manual_authorized_only` 項目在黑箱下只能列為 `PENDING_AUTH`。
- **不可只看首頁標頭**：HTML、`/api/*`、SSE、404 每一類端點都要分別檢查（兩次實戰都在子路徑出現落差）。
- **不可重複執行消耗配額**：對接付費或受限 LLM API 的目標，以觀察與單次無害驗證為限。
