# CGUAIR 模組化資安與 BUG 檢查目錄

本目錄提供長庚大學人工智慧與資通安全實務專案（CGUAIR）可持續擴充、機器可讀且對應國際與台灣政府資安基準之資安與功能／UX BUG 檢查標準。

## 目錄結構

```text
checklist/
├── README.md                              # 本文件：標準對照、編碼規範與擴充 SOP
├── schema.json                            # catalog.json 結構驗證定義（JSON Schema Draft-07）
├── catalog.json                           # 完整機器可讀檢查目錄（UTF-8 JSON）
└── categories/                            # 七大分類人工檢核與修復指引（繁體中文）
    ├── 01-recon-and-config.md             # 偵察、組態與傳輸安全（SEC-CFG）
    ├── 02-auth-and-session.md             # 身分鑑別與工作階段管理（SEC-AUTH）
    ├── 03-access-control-and-api.md       # 存取控制與 API 安全（SEC-ACC）
    ├── 04-input-output-and-client.md      # 輸入驗證、輸出編碼與前端防護（SEC-INP）
    ├── 05-supply-chain-and-infra.md       # 軟體供應鏈、基礎設施與稽核（SEC-SUP）
    ├── 06-ai-llm-security.md              # AI 與 LLM 應用安全（SEC-LLM）
    └── 07-functional-and-ux-bugs.md       # 功能流程與使用者體驗異常（BUG-UX）
```

## 參考主流標準對照表

| 標準代碼 | 完整名稱 | 版本 | 在本目錄涵蓋範圍 |
| :--- | :--- | :--- | :--- |
| `OWASP-TOP10-2025` | OWASP Top 10:2025 | 2025 | Web 十大核心風險（A01–A10，含 A03 供應鏈、A10 例外狀況） |
| `OWASP-ASVS-5.0` | OWASP Application Security Verification Standard | 5.0.0 | 驗證與工作階段、權限、輸入輸出、組態與架構安全基準 |
| `OWASP-WSTG-4.2` | OWASP Web Security Testing Guide | 4.2 | Web 偵察、組態、鑑別、工作階段與客戶端檢核方法 |
| `OWASP-API-2023` | OWASP API Security Top 10 | 2023 | API1–API10（BOLA/IDOR、認證、屬性暴露、速率限制、SSRF 等） |
| `OWASP-LLM-2025` | OWASP Top 10 for LLM Applications | 2025 | LLM01–LLM10（提示詞注入、輸出處理、過度代理權限、RAG 隔離、無上限消耗等） |
| `MODA-BASELINE` | 數位發展部資通安全署《資通系統防護基準》 | 現行 | 依系統防護等級（普／中／高）之存取控制、鑑別、組態與稽核規範 |
| `MODA-VULN-SLA` | 數位發展部資通安全署《各機關基於風險導向之弱點處置期限評估指引》 | 現行 | 風險嚴重度處置時限（Critical 3 天 / High 14 天 / Medium 60 天 / Low 下次更新） |

## Check ID 編碼規則

所有檢查項目 ID 嚴格遵循正規表達式：`^(SEC|BUG)-[A-Z]+-\d{3}$`

| 分類代碼 (`category`) | 前綴 (`prefix`) | 對應分類檔 | 主要涵蓋議題 |
| :--- | :--- | :--- | :--- |
| `01-recon-and-config` | `SEC-CFG` | `categories/01-recon-and-config.md` | TLS/HTTPS、安全標頭、版本揭露、Source Map、組態分離 |
| `02-auth-and-session` | `SEC-AUTH` | `categories/02-auth-and-session.md` | 身分鑑別、共用密碼、Cookie 屬性、前端儲存、Capability URL |
| `03-access-control-and-api` | `SEC-ACC` | `categories/03-access-control-and-api.md` | 預設拒絕、IDOR/BOLA、CORS、速率限制、SSRF、WebSocket |
| `04-input-output-and-client` | `SEC-INP` | `categories/04-input-output-and-client.md` | XSS、CSRF、注入、例外與錯誤處理 A10、上傳、SRI、前端機敏暴露 |
| `05-supply-chain-and-infra` | `SEC-SUP` | `categories/05-supply-chain-and-infra.md` | 相依鎖定與 CVE、SBOM、容器沙盒隔離、稽核日誌、MODA 基準 |
| `06-ai-llm-security` | `SEC-LLM` | `categories/06-ai-llm-security.md` | OWASP LLM01–LLM10（注入、洩漏、輸出 XSS、過度代理、RAG、配額） |
| `07-functional-and-ux-bugs` | `BUG-UX` | `categories/07-functional-and-ux-bugs.md` | Console/Network 錯誤、F5 狀態復原、AI 串流渲染、RWD、防呆、A11y |

## 檢查模式 (`mode`) 與安全邊界規範

為嚴格遵守授權測試邊界（ROE），每個項目均標註以下執行模式：

- `passive`：純被動或單次非侵入式觀察（如單次 TLS 握手、單次 HTTP 回應標頭或靜態設定盤點）。
- `browser_safe`：僅於授權瀏覽器正常操作、檢視 DevTools Console/Network/Storage 或輸入無害普通測試文字。
- `manual_authorized_only`：需進行白箱程式碼審查、雙測試帳號權限對測、獨立測試環境驗證或安全邊界複測；**嚴禁**在未授權或生產環境執行掃描、爆破或繞過驗證。

## 適用對象 (`applies_to`) 標籤

每個項目之 `applies_to` 陣列可包含以下值：`web`、`api`、`llm`、`sandbox`、`general`。

## 新增檢查項目 SOP

當團隊於專案實測或稽核過程中發現具通用性、可重複驗證的新風險模式時，依下列步驟沉澱回目錄：

1. **確認分類與編號**：選擇所屬分類（`01`–`07`），查詢 `catalog.json` 該分類目前最大流水號並遞增 1（例如 `SEC-AUTH-010`）。
2. **補齊 `catalog.json` 欄位**：依 `schema.json` 定義填寫完整欄位，確保包含 `id`、`category`、`title`、`description`、`standards`、`applies_to`、`mode`、`severity_default`、`check_steps`、`pass_criteria`、`remediation`、`added_date`、`source`。同步更新頂層 `updated_at` 與 `version`（Minor 或 Patch 遞增）。
3. **去識別化與安全合規檢核**：確認內容中**不含任何真實密碼、個人 URL token 或私密憑證**（必要時以 `<REDACTED>` 表示），且不包含破壞性測試或繞過防護指示。
4. **同步更新分類指南**：於對應 `categories/<category>.md` 補齊該 Check ID 的檢查細節、判定基準與修正建議。
5. **執行自動化驗證**：執行團隊驗證腳本確認 JSON 格式、Schema 一致性與分類文件完整性：

```powershell
python .agents/skills/cgu-vibecheck/scripts/validate_catalog.py
```

### 新增項目 JSON 範例

```json
{
  "id": "SEC-AUTH-010",
  "category": "02-auth-and-session",
  "title": "範例：短效交換碼與登入狀態降級防護",
  "description": "確認一次性登入連結於驗證後立即失效並清除瀏覽器網址列中的憑證片段。",
  "standards": [
    "OWASP Top 10:2025 A07",
    "OWASP ASVS v5.0.0 V7"
  ],
  "applies_to": ["web", "api"],
  "mode": "browser_safe",
  "severity_default": "High",
  "check_steps": [
    "開啟一次性登入連結後觀察瀏覽器網址列是否自動移除憑證參數。",
    "重整頁面確認原連結無法再次作為未驗證入口重複使用。"
  ],
  "pass_criteria": "一次性憑證交換完成後立即作廢，且網址列已清除敏感參數。",
  "remediation": "於後端驗證交換碼後立即標記已使用，設定 HttpOnly Session Cookie 並 302 重導向至無憑證路徑。",
  "added_date": "2026-12-17",
  "source": "example-sop"
}
```
