# 檢查目錄擴充與驗證指南（Checklist Extension Guide）

本指南說明如何將專案實戰稽核中發現的新資安風險模式或功能／UX BUG 沉澱為團隊可重複使用的標準條目，安全寫入 `checklist/catalog.json` 與對應 `checklist/categories/*.md` 並通過自動化驗證。

---

## 1. 何時應該擴充目錄？

在專案稽核（SOP 第 5 階段）完成後，若出現以下情形之一，應考慮新增或更新檢查條目：

1. **新興架構或框架風險未被既有條目明確涵蓋**（例如：Capability URL 單一連結 + 共用密碼閘道外洩、多租戶共用容器工作目錄與憑證隔離、AI 串流 WebSocket 未設 CSP/Frame 防護）。
2. **團隊開發專案重複出現的特定 BUG 或組態失誤**，可抽象為通用的檢核步驟與通過準則。
3. **國際或國內基準更新**（如 OWASP 或 MODA 指引新增要求）需同步補齊對照。

> [!IMPORTANT]
> 條目必須**通用化（Generalizable）**且**去識別化（Sanitized）**：不可寫入特定測試專案的真實密碼、Token、私密內網 IP 或可執行的攻擊 exploit / 繞過腳本。

---

## 2. 目錄結構與 Schema 規範

擴充前請先確認 `checklist/schema.json`（Draft-07）規範：

### 2.1 七大分類與 Check ID 編碼規則

Check ID 必須符合正規表達式 `^(SEC|BUG)-[A-Z]+-\d{3}$` 且全目錄唯一：

| 分類代碼 (`category`) | 前綴 (`prefix`) | 對應說明文件 | 涵蓋主題 |
| :--- | :--- | :--- | :--- |
| `01-recon-and-config` | `SEC-CFG` | `checklist/categories/01-recon-and-config.md` | TLS/HTTPS、安全標頭、資訊揭露、組態設定 |
| `02-auth-and-session` | `SEC-AUTH` | `checklist/categories/02-auth-and-session.md` | 身分鑑別、密碼策略、Cookie/Storage、Capability URL |
| `03-access-control-and-api` | `SEC-ACC` | `checklist/categories/03-access-control-and-api.md` | 存取控制、IDOR/BOLA、SSRF、CORS、速率限制 |
| `04-input-output-and-client` | `SEC-INP` | `checklist/categories/04-input-output-and-client.md` | 輸入驗證、XSS/CSRF、錯誤處理 A10、前端機敏暴露 |
| `05-supply-chain-and-infra` | `SEC-SUP` | `checklist/categories/05-supply-chain-and-infra.md` | 供應鏈相依、容器與多租戶沙盒隔離、稽核日誌、MODA |
| `06-ai-llm-security` | `SEC-LLM` | `checklist/categories/06-ai-llm-security.md` | OWASP LLM Top 10:2025（注入、輸出 XSS、代理權限、配額） |
| `07-functional-and-ux-bugs` | `BUG-UX` | `checklist/categories/07-functional-and-ux-bugs.md` | Console/Network 錯誤、狀態復原、AI 串流渲染、RWD |

### 2.2 每個條目（Item）必填與選填欄位

- **必填欄位**：
  - `id` (string)：依該分類最大流水號 + 1，如 `SEC-AUTH-010`。
  - `category` (string)：必須等於上述七大分類代碼之一。
  - `title` (string, ≥ 3 字元)：簡明標題。
  - `description` (string, ≥ 10 字元)：說明風險成因與檢核目的。
  - `standards` (array[string], ≥ 1 項)：對應標準，如 `"OWASP Top 10:2025 A01"`、`"MODA 資通系統防護基準"`。
  - `applies_to` (array[string], ≥ 1 項且不重複)：僅限 `"web"`、`"api"`、`"llm"`、`"sandbox"`、`"general"`。
  - `mode` (string)：僅限 `"passive"`、`"browser_safe"`、`"manual_authorized_only"`。若需主動越權、容器逃逸或白箱設定審查，**必須**標為 `"manual_authorized_only"`。
  - `severity_default` (string)：僅限 `"Critical"`、`"High"`、`"Medium"`、`"Low"`、`"Info"`。
  - `check_steps` (array[string], ≥ 1 項, 每項 ≥ 5 字元)：具體可執行的合規檢查步驟。
  - `remediation` (string, ≥ 10 字元)：可執行的程式碼或架構修復建議。
  - `added_date` (string)：`YYYY-MM-DD` 格式。
  - `source` (string, ≥ 3 字元)：來源標記（如 `"field-audit-platform-b-2026-12"`）。
- **選填欄位**：
  - `pass_criteria` (string, ≥ 5 字元)：明確定義何謂合規通過。
- 注意：`schema.json` 設定 `"additionalProperties": false`，不可加入未定義的額外欄位。

---

## 3. 標準擴充步驟（4 步完成）

1. **決定分類與流水號**：檢視 `checklist/catalog.json` 確認該分類目前最大編號，避免重複。
2. **更新 `checklist/catalog.json`**：
   - 使用 UTF-8 編碼新增 item 物件至 `items` 陣列對應分類尾端。
   - 同步更新頂層 `"updated_at"`（今日 `YYYY-MM-DD`）與 `"version"`（依語意化版本遞增 Minor 或 Patch，例如 `1.0.0` → `1.1.0`）。
3. **同步更新 `checklist/categories/<category>.md`**：
   - 於對應分類的繁體中文 Markdown 文件補上該 Check ID 的完整說明區塊（含標題、標準對照、檢查模式、預設嚴重度、檢查步驟、通過準則與修復建議）。
   - `validate_catalog.py` 會檢查該 Check ID 是否確實記錄於對應 `.md` 文件中。
4. **執行驗證腳本**：
   ```powershell
   python .agents/skills/cgu-vibecheck/scripts/validate_catalog.py
   ```
   確認回傳 exit code `0` 且統計總數與各分類數量符合預期後，方可視為擴充完成。
