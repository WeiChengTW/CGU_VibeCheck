# Vibe Coding 上線前自檢清單（開發者版）

給「用 AI 寫完、準備上線」的開發者：照 `0-scan.md` → 段 1～4 → `5-verdict-and-sources.md` 的順序跑完，就能判定 Go / No-Go。

這份清單整合三個來源：本團隊兩次實戰稽核（受測平台 A、B）、OWASP 與 MODA 基準，以及業界公開的 vibe coding 檢查清單（出處見 `5-verdict-and-sources.md`）。每個項目都對應到 `checklist/catalog.json` 的 Check ID，報告直接沿用這些 ID 即可。

## 為什麼 AI 寫的程式要特別查

- AI 產生的程式碼約有 38–45% 含 OWASP Top 10 弱點（Veracode 2025–2026）。語法幾乎不會錯，錯的是權限、組態與商業邏輯。
- Escape 掃描 1.4K 個 vibe-coded 上線應用，找到 2,000+ 個高風險弱點、400+ 組外洩金鑰、175 處 PII 暴露。
- Lovable（CVE-2025-48757，CVSS 9.3）：AI 產生的 Supabase 專案沒設 RLS，170 個專案、303 個端點可以直接讀出整張表。
- Replit／SaaStr（2025-07）：AI Agent 在程式凍結期間刪掉正式資料庫。根因是開發與正式環境共用同一個 DB，「不要動正式資料」只是一句提示，不是系統強制的邊界。
- AI 一直「再修一下」，弱點反而越多。請 AI「寫得安全一點」有幫助，但不能取代檢查。

## 前提與邊界（自檢模式）

- **對象**：你自己的程式碼、你自己的 local／staging 環境、你自己的 BaaS 專案（Supabase、Firebase 等）。
- **`manual_authorized_only` 項目必須親手驗證**：IDOR、注入、Rate Limit、Prompt Injection 這類項目，自檢時要在 local 或 staging 用測試帳號實際測過。**不可以**用 `PENDING_AUTH` 帶過，那是外部稽核者沒有權限時才用的狀態。
- **不准在正式環境做破壞性測試，也不准使用真實使用者的資料**。爆量、刪除、注入這類測試一律在 staging 做。
- 第三方服務（學校 SSO、別人的 API）不屬於你的系統，**不要**對它們做主動測試。

---

## 0. 三步驟總覽

先看原始碼判斷**專案類型**（可複選），寫進報告開頭。類型決定哪些項目要做、哪些直接判 `N/A`（N/A 也要寫一句理由）：

| 類型 | 判斷依據 | 重點 | 通常 N/A |
| :--- | :--- | :--- | :--- |
| 網站／API | 有 Flask、Express、Next.js 等伺服器 | V01–V12 全部 | — |
| Bot（LINE、Discord） | 有 webhook、LIFF | V02 webhook 簽章、V03 群組／聊天室 ID 的成員檢查、V06 聊天紀錄、V10 | 沒有 LLM 時 V10 |
| 瀏覽器擴充功能 | 有 `manifest.json` | V08 擴充功能那一條、V04 DOM 注入、V01 | V05、V07、V09 的伺服器標頭 |
| 本機工具／只綁 localhost 的服務 | 綁 `127.0.0.1`、桌面程式、CLI | V09 本機服務那一條、V12 通道與 fail-closed | V07、V09 的 HSTS／TLS |
| ML／研究 repo | 訓練腳本、notebook、checkpoint | V01、V06 資料與授權、V08 模型載入那一條 | V02–V05、V07、V09 |
| 手機 App | `AndroidManifest.xml`、`Info.plist`、`pubspec.yaml`、Expo `app.json` | 加做 V13（`4a-mobile-app.md`）；後端照網站／API 做 | — |
| 正式部署／委託專案 | 學校或機關委託、自管主機或 VPS、雲端帳號、Terraform 等 IaC | **必做** V14（`4b-infra-ops.md`），而且要在部署前完成；不確定會不會正式部署就當成要做 | 只用 Vercel、Supabase 這類全代管平台時 V14 判 N/A |

1. **自動掃描**（約 5 分鐘）：`prelaunch_scan.py`，外加相依套件稽核（本檔第 1 節）。
2. **12 項必查**（約 1–3 小時）：分 4 段，每段 3 項，**一次只讀一段、做完寫進報告再讀下一段**：
   - 段 1 `1-secrets-authz-idor.md`：V01 金鑰、V02 伺服器端授權、V03 IDOR／RLS
   - 段 2 `2-injection-auth-exposure.md`：V04 注入與 XSS、V05 登入與 Session、V06 資訊暴露
   - 段 3 `3-abuse-supply-headers.md`：V07 濫用與成本、V08 供應鏈、V09 標頭與 CORS
   - 段 4 `4-llm-agent-hygiene.md`：V10 LLM、V11 Agent 與部署環境、V12 上線衛生
   - 段 4a `4a-mobile-app.md`：V13 手機 App（有 App 才做，否則 N/A）
   - 段 4b `4b-infra-ops.md`：V14 正式部署與基礎設施（**正式部署必做，部署前完成**；只用全代管平台才 N/A）
3. **Go/No-Go 判定**：讀 `5-verdict-and-sources.md`，寫進報告第 1 節。

---

## 1. 自動掃描

```powershell
# 1) 本技能內建掃描（只用標準庫）：金鑰（含 ngrok 通道 token）、注入、XSS、RLS、CORS、Debug、fail-open 預設密鑰、JWT、TLS 驗證關閉、Agent 全權限，
#    以及「.gitignore 有列卻仍被追蹤的檔案」和 repo 裡的照片／影音／資料檔
#    <SKILL_DIR> = SKILL.md 所在資料夾（複製安裝在 .agents/skills/cgu-vibecheck，plugin 安裝在 plugin 快取目錄）
python <SKILL_DIR>/scripts/prelaunch_scan.py . --build-dir dist
#    Next.js 用 --build-dir .next；先 build 再掃，才看得到打包後的 Bundle 與 .map
#    exit code 1 = 有 BLOCK → No-Go；REVIEW 要逐條人工確認

# 2) 相依套件已知弱點
npm audit --omit=dev                 # Node
python -m pip_audit                  # Python（需先 pip install pip-audit）

# 3) Git 歷史裡的金鑰（就算現在刪了，歷史紀錄裡還在）
git log --all -p -G "sk-|AKIA|service_role|PRIVATE KEY" --oneline | Select-Object -First 40
```

有安裝的話，可以加掃以下工具（業界常用，非必要）：`gitleaks detect`（掃整段 Git 歷史的金鑰）、`semgrep --config auto`（SAST）、`bandit -r .`（Python）、CodeQL。BaaS 平台請開啟官方檢查工具：Supabase **Security Advisor**、Firebase **Local Emulator Suite** 的安全規則單元測試。

> 掃描器只會用 regex 比對，沒命中不代表安全。V02、V03、V07 這類邏輯問題掃描器抓不到，只能靠段 1～4 手動驗證。

下一步：讀 `1-secrets-authz-idor.md`。
