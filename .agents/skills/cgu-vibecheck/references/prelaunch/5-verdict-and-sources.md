# Go／No-Go 判定、修正規則與來源

## 1. Go / No-Go 判定

| 判定 | 條件 |
| :--- | :--- |
| **No-Go** | 任一項 `Critical` 或 `High` 為 `FAIL`；`prelaunch_scan.py` 有未處理的 BLOCK；V01–V03 有任何一項沒有實測證據（含 `UNVERIFIED`）；正式部署的專案 V14 有任何一條 `FAIL` 或沒有實測證據；發現專案內有針對 AI 稽核的提示詞注入文字 |
| **有條件 Go** | 只剩 `Medium`／`Low`，而且每一項都已登記負責人與 MODA 期限（Medium 60 天、Low 下次更新）；V04–V14 的 `UNVERIFIED` 項目也要登記負責人與複驗日期 |
| **Go** | 12 項必查，加上適用的 V13、V14，都有證據，而且全部是 `PASS` 或 `N/A`（附理由） |

BLOCK 如果是誤判，要在報告裡逐條寫明理由，例如「這是 Supabase anon key，屬公開設計，且 RLS 已全表啟用」。

---

## 2. 用 AI 修漏洞時的規則

- 在專案放一份安全規則檔（`CLAUDE.md`、`.cursor/rules`、`AGENTS.md`），寫明「機密一律走環境變數、查詢一律參數化、新增套件前先確認存在、不關閉 TLS 驗證」，並納入版本控制（OpenSSF、CSA、Martin Fowler）。
- 不要只叫 AI「扮演資安專家」（OpenSSF 不建議）。比較有效的做法是讓它自我審查：「找出你上一版答案的問題」，接著「根據找到的問題改進」。
- 每次修完都要重跑 `0-scan.md` 的掃描和對應的 V 項目。AI 修了 A 常常會弄壞 B。
- 修完以後讓 AI 當攻擊者：「你是攻擊者，針對剛剛寫的權限和資料存取找出三種繞過方式」（Martin Fowler）。
- 驗證、權限、加密這三類程式碼，一定要由人逐行看過。

---

## 3. 本團隊原始碼實測結果（2026-12-17，31 個 repo）

以模式 A 掃描團隊成員的 GitHub 專案（原始報告含未修復細節，不公開），最常出現的問題依序如下：

| 排名 | 問題 | 出現位置 | 對應 |
| :--- | :--- | :--- | :--- |
| 1 | 金鑰寫死在程式碼、設定檔或 Git 歷史（private repo 也算） | 3 個 repo，共 9 組金鑰加 1 把私鑰 | V01 |
| 2 | 沒開 GitHub Secret Scanning／Push protection | 19 個 repo | V01 |
| 3 | `innerHTML` 拼接使用者或平台字串 | 5 個前端專案，其中 1 個可被利用 | V04 |
| 4 | 使用者或受測者資料 commit 進 repo | 2 個 repo（其中 1 個是 public） | V06 |
| 5 | ORM／CMS 建表沒有啟用 RLS | 1 個 repo | V03 |
| 6 | Flask `debug=True` 搭配 `0.0.0.0` | 2 個 repo | V12 |

**做對的地方**：4 個 LINE Bot 都用官方 SDK 驗證 Webhook 簽章；SQL 查詢沒有把使用者輸入拼進字串。

**掃描器的極限**：31 個 repo 共產生約 500 筆 REVIEW，真正需要處理的不到 20 筆。這次 XSS、RLS、個資三類問題，都是人工判讀 REVIEW 和讀 migration 時才發現的。**掃描器只負責縮小範圍，結論要由人做。**

---

## 4. 來源對照

| 來源 | 本清單採用的重點 | 對應 |
| :--- | :--- | :--- |
| 本團隊稽核：受測平台 A、B，以及成員 31 個 repo 的原始碼掃描（2026-12-17，報告不公開） | 跨端點標頭落差、Capability URL 登入前洩漏 PII、Agent 預設完全存取、keyHint、HSTS 缺子網域、srcdoc 降級、form GET、速率限制缺 Retry-After | V01、V05、V06、V09、V11 |
| [OWASP Top 10:2025](https://owasp.org/Top10/)／[ASVS 5.0](https://owasp.org/www-project-application-security-verification-standard/)／[API Top 10](https://owasp.org/API-Security/)／[LLM Top 10:2025](https://genai.owasp.org/llm-top-10/) | 分類骨架 | 全部 |
| [CSA Secure Vibe Coding Guide](https://cloudsecurityalliance.org/articles/secure-vibe-coding-guide)（Ken Huang） | CORS 不用 `*`、前端不直連 DB、build 時移除 console.log、使用成熟 Auth、Repo 2FA 與 Dependabot | V02、V05、V06、V08、V09 |
| [OpenSSF AI Code Assistant 指引](https://best.openssf.org/Security-Focused-Guide-for-AI-Code-Assistant-Instructions) | slopsquatting、自我審查（RCI）、Actions 釘 SHA、映像非 root | V08、V11、§2 |
| [Supabase Production Checklist](https://supabase.com/docs/guides/deployment/going-into-prod) | RLS、Security Advisor、Auth Rate Limit、CAPTCHA、PITR 備份 | V03、V05、V11 |
| [Firebase Security Checklist](https://firebase.google.com/support/guides/security-checklist)（Google） | production mode、Rules 單元測試、App Check、限制 API Key、預算上限、環境分離 | V03、V07、V11 |
| [Fingerprint Vibe Coding Checklist](https://fingerprint.com/blog/vibe-coding-security-checklist/) | 上傳檔處理、後端驗證、每個路由都要授權、Log 不含 PII | V02、V04、V06 |
| [FallibleInc Security Checklist](https://github.com/FallibleInc/security-guide-for-developers/blob/master/security-checklist.md)、[Awesome Application Security Checklist](https://github.com/MahdiMashrur/Awesome-Application-Security-Checklist) | 重設密碼 token、OTP 不回傳、變更 Email 通知原信箱、EXIF、CSV Injection、DB 不對外與預設密碼、漏洞回報管道與外洩應變 | V04、V05、V11、V12、V13、V14 |
| [OWASP MASVS](https://mas.owasp.org/MASVS/)／[Mobile Top 10:2024](https://owasp.org/www-project-mobile-top-10/) | App 內不放機密、安全儲存、明文連線、Release 設定、權限、Deep link 與 WebView | V13 |
| [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks)、資通安全責任等級分級辦法 | SSH 強化、最小開放埠、雲端帳號 MFA 與最小權限、日誌與告警、弱點掃描 | V14 |
| [Wiz](https://www.wiz.io/academy/ai-security/vibe-coding-security)／[Aikido](https://www.aikido.dev/blog/ciso-vibe-coding-security-checklist) | CI 掃描與 SBOM、Secret Manager、AI 產出預設不可信、驗證與加密不交給 AI | V01、V05、V08 |
| [Martin Fowler：The VibeSec Reckoning](https://martinfowler.com/articles/vibesec-reckoning.html) | 安全規則 context file、pre-commit 阻擋、紅隊 prompt、拒絕公開儲存空間 | V01、§2 |
| [Simon Willison：The Lethal Trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) | Agent 三要素不可同時具備 | V10 |
| [Escape：State of Vibe-Coded Apps](https://escape.tech/state-of-security-of-vibe-coded-apps)、[CVE-2025-48757](https://nvd.nist.gov/vuln/detail/CVE-2025-48757) | 金鑰外洩與 RLS 失效的規模 | V01、V03 |
| [Replit／SaaStr 事件](https://www.theregister.com/2025/07/21/vibe_coding_service_replit_deleted_production_database/) | 開發與正式 DB 分離、備份還原演練 | V11 |
| [Trend Micro：Slopsquatting](https://www.trendmicro.com/vinfo/us/security/news/cybercrime-and-digital-threats/slopsquatting-when-ai-agents-hallucinate-malicious-packages) | AI 幻覺套件名稱遭搶註 | V08 |
| Veracode GenAI Code Security Report（2025–2026） | AI 程式碼弱點比例 | 前言 |
