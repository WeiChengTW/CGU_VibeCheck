# CGU_VibeCheck：上線前資安自檢與 BUG 檢核標準庫

本專案為長庚大學人工智慧與資通安全實務（CGUAIR）建立可持續擴充、符合國際與台灣政府資安基準的「模組化資安與功能／UX BUG 檢查目錄」及團隊共用自動化稽核 SKILL（`cgu-vibecheck`）。

- **想學資安**：從下面的[資安互動手冊](#資安互動手冊)開始，不用安裝。
- **想檢查自己的專案**：看[安裝](#安裝)，再對 AI 說「上線前幫我做資安自檢」。

---

## 資安互動手冊

給用 AI 寫程式、沒有資安背景的同學。**[線上版直接打開](https://claude.ai/artifact/1ezUzM3avKtDY1J1MKsiUX)**，或用瀏覽器開啟 clone 下來的 [docs/security-handbook.html](docs/security-handbook.html)。

- **31 課**：常見資安錯誤、AI 開發常見錯誤、正式部署與手機 App。課程有可以操作的示範，看得到攻擊怎麼發生、怎麼擋。
- **漏洞商店**：一間故意留了 7 個洞的模擬購物網站。你扮演攻擊者 Bob 找出漏洞，再打開防護，用同一招重打一次。每關都有提示、正確寫法，以及可以直接跟 AI 說的修正要求。卡關可以看[解答影片](https://youtu.be/QJOY9rzHdUg)（有雷，約 5 分鐘）。
- **隨查隨用**：名詞小抄、上線前速查、出事了怎麼辦，還有對應本專案 V01–V14 檢查項目的對照表。

漏洞商店的伺服器是在你的瀏覽器裡模擬的，不會連到任何真實網站。學到的手法只能用來檢查自己的專案，或你有取得授權的系統。

只想看文字，可以讀 [Markdown 版](docs/security-handbook.md)。各課的說明、程式碼和參考連結都有，但沒有互動示範，漏洞商店也只整理了修法。

---

## 專案目錄結構

```text
CGU_VibeCheck/
├── README.md                                              # 本文件：專案總覽與使用方式
├── LICENSE                                                # MIT 授權
├── SECURITY.md                                            # 本專案的漏洞回報方式
├── CONTRIBUTING.md                                        # 新增檢查項目與掃描規則的規範
├── PRODUCT.md                                             # 互動手冊的讀者、目標與內容原則
├── DESIGN.md                                              # 互動手冊的視覺規範
├── .github/workflows/ci.yml                               # 每次 push／PR 跑目錄驗證、self-test、自我掃描
├── .claude-plugin/marketplace.json                         # Plugin 市集清單（Claude Code 與 Codex 共用）
├── .agents/
│   ├── .claude-plugin/plugin.json                         # Plugin 設定（plugin 根目錄是 .agents/）
│   └── skills/
│       └── cgu-vibecheck/                         # 團隊共用資安檢核 SKILL（專案層級隔離）
│           ├── SKILL.md                                   # 路由與鐵則：模式 A 上線前自檢 / 模式 B 5 階段稽核
│           ├── references/                                # 按需載入之安全規範與分級參考
│           │   ├── roe-and-safety-rules.md                # 授權驗證、瀏覽器優先、共用容器白箱審查、去識別化
│           │   ├── severity-and-moda-sla.md               # 五級嚴重度與 MODA 弱點處置期限（3/14/60 天）
│           │   ├── checklist-extension-guide.md           # 目錄擴充 Schema 規範與驗證指引
│           │   ├── audit-sop.md                           # 模式 B 五階段詳細步驟
│           │   └── prelaunch/                             # 模式 A 分段自檢：0 掃描 → 1～4 段 V01–V12 → 4a 手機 App V13（有 App 才做）→ 4b 正式部署 V14（部署前必做）→ 5 判定
│           ├── checklist/                             # 模組化資安與 BUG 檢查目錄（v1.4.0，共 79 項）
│           │   ├── README.md                          # 目錄編碼規則、標準對照與擴充範例
│           │   ├── schema.json                        # JSON Schema (Draft-07)
│           │   ├── catalog.json                       # 機器可讀完整檢查項目（UTF-8 JSON）
│           │   └── categories/                        # 七大分類繁體中文檢核與修復指引
│           │       ├── 01-recon-and-config.md         # SEC-CFG：偵察、組態與傳輸安全（10 項）
│           │       ├── 02-auth-and-session.md         # SEC-AUTH：身分鑑別與工作階段管理（12 項）
│           │       ├── 03-access-control-and-api.md   # SEC-ACC：存取控制與 API 安全（10 項）
│           │       ├── 04-input-output-and-client.md  # SEC-INP：輸入驗證、輸出編碼與前端防護（10 項）
│           │       ├── 05-supply-chain-and-infra.md   # SEC-SUP：供應鏈、多租戶容器與稽核日誌（15 項）
│           │       ├── 06-ai-llm-security.md          # SEC-LLM：AI / LLM 應用安全（13 項）
│           │       └── 07-functional-and-ux-bugs.md   # BUG-UX：功能流程、Console/Network 與 RWD（9 項）
│           ├── assets/
│           │   └── audit-report-template.md               # 標準資安與 BUG 檢核報告範本
│           └── scripts/                                   # Python 3 標準庫自動化工具（UTF-8）
│               ├── prelaunch_scan.py                      # 上線前靜態快篩（金鑰/通道 token/注入/RLS/CORS/fail-open/已追蹤的忽略檔與個資媒體檔等）
│               ├── init_audit_report.py                   # 依模組篩選目錄並生成報告初稿
│               └── validate_catalog.py                    # 驗證 catalog.json、schema.json 與分類文件
├── docs/
│   ├── security-handbook.html                             # 資安互動手冊：31 課與漏洞商店（直接用瀏覽器開）
│   └── security-handbook.md                               # 手冊的純文字版
└── checklist/
    └── README.md                                          # 指向技能資料夾內的檢查目錄
```

---

## 安裝

### 方式一：Plugin 安裝（建議）

一行指令就能在所有專案使用，不會在你的專案多出檔案。

**Claude Code**（在對話框輸入；需 2.1.275 以上，舊版請用下面兩行的寫法）：

```text
/plugin install cgu-vibecheck --marketplace WeiChengTW/CGU_VibeCheck
```

```text
/plugin marketplace add WeiChengTW/CGU_VibeCheck
/plugin install cgu-vibecheck@cgu-vibecheck
```

**Codex**（在終端機執行）：

```bash
codex plugin marketplace add WeiChengTW/CGU_VibeCheck
codex plugin add cgu-vibecheck@cgu-vibecheck
```

更新：Claude Code 執行 `claude plugin marketplace update cgu-vibecheck` 再 `claude plugin update cgu-vibecheck@cgu-vibecheck`；Codex 執行 `codex plugin marketplace upgrade cgu-vibecheck`。

### 方式二：連結安裝（想自己改技能內容時用）

先 clone 到固定位置，再把技能資料夾**連結**到 Agent 的全域技能目錄。你在 clone 裡改的內容會直接生效，`git pull` 即可更新：

```powershell
# Windows PowerShell（junction 不需要系統管理員權限）
git clone https://github.com/WeiChengTW/CGU_VibeCheck.git $HOME\CGU_VibeCheck
New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null
New-Item -ItemType Junction -Path $HOME\.claude\skills\cgu-vibecheck -Target $HOME\CGU_VibeCheck\.agents\skills\cgu-vibecheck
```

```bash
# macOS / Linux
git clone https://github.com/WeiChengTW/CGU_VibeCheck.git ~/CGU_VibeCheck
mkdir -p ~/.claude/skills
ln -s ~/CGU_VibeCheck/.agents/skills/cgu-vibecheck ~/.claude/skills/cgu-vibecheck
```

Codex 等 Agent 把上面的 `.claude/skills` 換成 `.agents/skills`。用連結的好處是更新時只要執行 `git -C ~/CGU_VibeCheck pull`。

### 方式三：複製進單一專案

技能是一個獨立的資料夾（檢查目錄也在裡面），整個複製到你的專案即可。缺點是不會自動更新：

```text
你的專案/
└── .agents/skills/cgu-vibecheck/   ← Codex 等 Agent 用這個路徑
    或 .claude/skills/cgu-vibecheck/ ← Claude Code 用這個路徑
```

接著對 AI 說「上線前幫我做資安自檢」，AI 會自動載入技能並進入模式 A。電腦需要 Python 3，不需要安裝其他套件。

使用網頁版 ChatGPT／Claude（AI 不能執行腳本）時，請自己在終端機執行 `python .agents/skills/cgu-vibecheck/scripts/prelaunch_scan.py .`，再把輸出和 `references/prelaunch/` 裡的檔案依序貼給 AI，一次貼一段。

> 稽核報告會輸出到 `reports/`，裡面可能有漏洞細節。`init_audit_report.py` 建立報告資料夾時，會自動在裡面放一個內容為 `*` 的 `.gitignore`，所以就算你忘了改根目錄的 `.gitignore`，報告也不會被 commit。請不要刪掉這個檔案。

---

## 團隊如何使用 `cgu-vibecheck` SKILL

1. **在專案內呼叫 AI Agent 執行稽核**：於本工作區中要求 AI 執行「資安檢查」、「上線前安全健檢」、「依照 OWASP / MODA 基準稽核專案」或「擴充資安檢查目錄」時，AI 會自動載入 [.agents/skills/cgu-vibecheck/SKILL.md](.agents/skills/cgu-vibecheck/SKILL.md) 依情境走模式 A（開發者上線前自檢，分段執行 V01–V12，有手機 App 再加做 V13；委託專案、自管主機或雲端部署**必做 V14，而且要在部署前完成**，說「部署前檢查」就會先跑這段）或模式 B（5 階段稽核）。
2. **嚴守授權安全邊界（ROE）**：
   - 先確認目標授權範圍與測試窗口，**禁止未授權掃描、暴力破解或繞過 CAPTCHA**。
   - 具備網頁介面之目標採**瀏覽器優先實測**，完成後才補做單次非侵入式 TLS／標頭觀察。
   - 多租戶共用容器或 AI 程式碼沙盒採**白箱組態審查**（檢視 `Dockerfile` / `docker-compose.yml`），嚴禁在線上環境嘗試越權或容器逃逸。
   - 所有報告與紀錄必須**去識別化**（真實密碼、金鑰與個人 URL Token 一律替換為 `<REDACTED>`）。
3. **採納實戰回饋閉環**：每次稽核完成後，將具通用性的新風險模式沉澱回技能資料夾內的 `checklist/catalog.json` 與 `checklist/categories/*.md`，並執行 `validate_catalog.py` 確保結構與文件一致。

---

## 常用自動化腳本（Windows PowerShell 5.1）

所有腳本僅依賴 Python 3 標準庫並強制使用 UTF-8 編碼讀寫，無需安裝額外套件：

### 1. 驗證檢查目錄完整性 (`validate_catalog.py`)

每次擴充 `.agents/skills/cgu-vibecheck/checklist/catalog.json` 或分類文件後，執行以下指令確認 JSON 結構、Schema 欄位、Check ID 格式與對應 Markdown 文件皆通過驗證：

```powershell
python .agents/skills/cgu-vibecheck/scripts/validate_catalog.py
```

支援選填參數：
- `--catalog <路徑>`：指定其他 `catalog.json` 檔案
- `--schema <路徑>`：指定其他 `schema.json` 檔案
- `--categories-dir <路徑>`：指定分類 `.md` 資料夾

### 2. 初始化新專案報告初稿 (`init_audit_report.py`)

依受測系統類型篩選對應檢查項並套用 [audit-report-template.md](.agents/skills/cgu-vibecheck/assets/audit-report-template.md) 生成報告草稿：

```powershell
python .agents/skills/cgu-vibecheck/scripts/init_audit_report.py `
  --project "MyCampusApp" `
  --modules "web,api,llm,sandbox,general,bug" `
  --output "reports/2026-12-17-my-campus-app/audit_report.md"
```

- `--modules` 支援逗號分隔：`web`、`api`、`llm`、`sandbox`、`general`、`bug`（省略時預設載入 `all`）。
- 腳本會自動將 `mode: "manual_authorized_only"` 項目列入第 6 節「待授權白箱／獨立測試環境人工複驗項目清單」，避免稽核人員在黑箱階段誤觸越界測試。

## 貢獻與授權

- 想新增檢查項目或掃描規則：請看 [CONTRIBUTING.md](CONTRIBUTING.md)。每個 PR 都會由 CI 跑目錄驗證、掃描器 self-test 與自我掃描。
- 發現本專案的漏洞：請照 [SECURITY.md](SECURITY.md) 私下回報，不要開公開 Issue。
- 授權：[MIT](LICENSE)。
