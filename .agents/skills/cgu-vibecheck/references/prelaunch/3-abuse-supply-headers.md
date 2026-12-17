# 段 3：濫用、供應鏈、標頭（V07–V09）

每一項都要在報告寫下：**怎麼驗、看到什麼（證據）、PASS／FAIL／N/A／UNVERIFIED**。**標 PASS 一定要附出處**：實際讀過的 `檔案路徑:行號`，或指令與輸出摘要；沒讀到相關程式碼、沒跑過驗證，就只能標 `UNVERIFIED`，不可以標 PASS。以下的 `<staging>` 一律代換成你自己的測試網址。

### V07 濫用與成本上限（Denial of Wallet）　`SEC-ACC-004`・`SEC-AUTH-008`・`SEC-LLM-010`
- [ ] 登入、註冊、寄信、LLM 呼叫、檔案上傳都有伺服器端的速率限制，超過時回 `429`，最好再加上 `Retry-After` 標頭。在 staging 實測：
  ```powershell
  1..20 | ForEach-Object { curl.exe -s -o NUL -w "%{http_code} " -X POST -d "user=test&pass=wrong" https://<staging>/login }
  ```
- [ ] LLM 有每位使用者的 Token 或次數配額，而且在**後端**扣額度，同時有併發鎖，避免平行請求灌爆額度。
- [ ] 雲端有預算警示和支出上限；Serverless 設最大實例數（Firebase）。

### V08 相依套件與供應鏈　`SEC-SUP-001`・`SEC-SUP-002`・`SEC-SUP-014`・`SEC-LLM-003`・`SEC-SUP-013`
- [ ] **防範 slopsquatting（`SEC-SUP-014`）**：AI 建議的每個新套件，都要先確認它真的存在、維護者可信、下載量正常，名稱也不是看起來很像的拼字變體：
  ```powershell
  npm view <pkg> name time.created repository.url maintainers
  pip index versions <pkg>    # 或到 pypi.org 看專案頁
  ```
- [ ] lockfile 有 commit；`npm audit`／`pip-audit` 沒有 High 以上的弱點；移除沒用到的套件；開啟 Dependabot。
- [ ] GitHub Actions 釘選到 commit SHA；CI 的機密放在 Secrets，不寫進 workflow 檔（OpenSSF）。
- [ ] 容器映像釘選 digest、用非 root 使用者執行（OpenSSF）。
- [ ] **ML 模型與資料（`SEC-LLM-003`）**：`pickle.load`、`joblib.load`、`torch.load` 載入的檔案能執行任意程式碼，只能載入自己產生的檔案；`torch.load` 加上 `weights_only=True`，下載的模型優先用 safetensors。公開的資料集樣本、圖表與 checkpoint 要先確認資料集授權允許再散布。
- [ ] **瀏覽器擴充功能（有 `manifest.json`）**：`permissions` 和 `host_permissions` 只要必要的（不要 `<all_urls>`、不要用不到的 `tabs`／`cookies`）；不從遠端載入程式碼；從遠端抓的資料（JSON、SQLite）來源要固定在自己控制的位置（最好釘選到特定 commit 或附雜湊比對），放進頁面時用 `textContent`，不用 `innerHTML`；content script 不把頁面資料或使用者的成績、課表送到第三方。
- [ ] 對外提供下載的工具附 SHA256 校驗碼。實戰案例：受測平台 A 的 `.zip` 沒有附。

### V09 傳輸、標頭、CORS 與嵌入　`SEC-CFG-001～003`・`SEC-CFG-010`・`SEC-ACC-003`・`SEC-INP-007`・`SEC-INP-009`・`SEC-INP-010`
- [ ] HTTP 一律轉到 HTTPS；TLS 1.2 以上；HSTS 含 `includeSubDomains`。兩個實戰案例都漏了 `includeSubDomains`。
- [ ] **每一種端點都要檢查標頭，不能只看首頁**。實戰案例：受測平台 A 的子應用標頭完整，主站卻全部缺失；受測平台 B 的 `/api/*` 少了 CSP，還出現重複的 `nosniff, nosniff`。
  ```powershell
  foreach ($p in "/", "/login", "/api/<任一端點>", "/this-should-404") { "== $p"; curl.exe -s -o NUL -D - "https://<staging>$p" | Select-String "^(HTTP|content-security|strict-transport|x-frame|x-content-type|referrer-policy|permissions-policy|access-control|server|x-powered)" }
  ```
  通過標準：上述每個路徑都有 CSP（或 `frame-ancestors`）、`X-Content-Type-Options`、`Referrer-Policy`、`Permissions-Policy`，而且沒有重複的標頭。
- [ ] CORS 只允許白名單來源；帶憑證的請求絕對不能用 `*`。Flask 的 `CORS(app)` 等於全開；`CORS(app, supports_credentials=True)` 沒有指定 `origins` 時，會把任何請求的 Origin 原樣回傳並允許帶 Cookie。
- [ ] **只綁 `127.0.0.1` 的本機服務不代表安全**：你用同一台電腦瀏覽的任何網頁，都能對 `http://127.0.0.1:<port>` 發請求；只要開了 CORS 又沒有驗證，那個網頁就能讀到回應（例如照片、log）或觸發動作。本機服務一樣要驗證（至少要一組隨機 token），CORS 只開給自己的前端。
- [ ] CDN 自動注入的腳本（例如 Cloudflare Beacon）不能和自己的 CSP 衝突，Console 裡不應出現被 CSP 擋下的錯誤；外部腳本要加 SRI。
- [ ] 外部內容放進 iframe 要加 `sandbox`（不給 `allow-same-origin`），`fetch` 失敗時**不能**退回沒有 sandbox 的 iframe；`postMessage` 要指定精確的 targetOrigin。

---

**本段完成條件**：三項都已在報告寫下證據與 PASS／FAIL／N/A／UNVERIFIED。完成後才讀 `4-llm-agent-hygiene.md`。
