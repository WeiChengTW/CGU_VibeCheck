# 段 2：注入、登入、資訊暴露（V04–V06）

每一項都要在報告寫下：**怎麼驗、看到什麼（證據）、PASS／FAIL／N/A／UNVERIFIED**。**標 PASS 一定要附出處**：實際讀過的 `檔案路徑:行號`，或指令與輸出摘要；沒讀到相關程式碼、沒跑過驗證，就只能標 `UNVERIFIED`，不可以標 PASS。以下的 `<staging>` 一律代換成你自己的測試網址。

### V04 注入與 XSS　`SEC-INP-003`・`SEC-INP-001`・`SEC-INP-005`・`SEC-ACC-005`
- [ ] SQL／NoSQL 全部使用參數化查詢或 ORM。不可以用 f-string、`+` 或 `${}` 把輸入拼進 SQL。
- [ ] 系統指令一律用陣列形式傳參數，不用 `shell=True`、`os.system`、`exec` 處理使用者輸入。
- [ ] 渲染 HTML 時，使用者內容與 **LLM 輸出**都要先消毒（DOMPurify）。`dangerouslySetInnerHTML`、`v-html`、`innerHTML` 每一處都要逐條確認。
- [ ] **第三方平台給的字串也屬於使用者輸入**：LINE／Discord 顯示名稱、群組名稱、OAuth 頭像 URL，任何人都能改成 HTML。放進 LIFF 或網頁的 `innerHTML` 前一定要跳脫。實戰案例：一個 LIFF 前端把使用者自訂名稱和成員顯示名稱直接放進 `innerHTML`，形成 stored XSS。
- [ ] 輸入在**後端**驗證型別、長度和格式。前端驗證只是使用者體驗，不算防護。
- [ ] 上傳檔案：用白名單限制類型、限制大小、存在 web root 以外的位置、用亂數重新命名、不信任使用者給的檔名（Fingerprint）。
- [ ] 使用者上傳的照片在儲存或公開前移除 EXIF（GPS 座標、拍攝裝置），例如用 Pillow 重新存檔。
- [ ] **匯出 CSV／Excel**：開頭是 `=`、`+`、`-`、`@` 的儲存格前面加 `'`，否則 Excel 打開時會被當成公式執行（CSV Injection）。
- [ ] 伺服器替使用者抓外部 URL 時（預覽、匯入、Agent 工具），要擋掉內網位址與 `169.254.169.254`（SSRF）。

### V05 登入與 Session　`SEC-AUTH-*`
- [ ] 使用成熟的驗證方案，例如學校 SSO／Entra ID、Supabase Auth、Auth0。**不要讓 AI 從零寫登入或加密邏輯**（CSA、Aikido）。
- [ ] **LINE LIFF／LINE Login**：前端把 ID token 或 access token 送到後端，由後端向 LINE 驗證（`/oauth2/v2.1/verify` 或 `/v2/profile`）後取得 userId。不能直接相信前端送來的 userId 或 `liff.getProfile()` 的結果，也不能在缺少 Channel ID 時退回信任前端（見 V12 fail closed）。
- [ ] 密碼用 bcrypt、argon2 或 scrypt 雜湊；不能用 MD5、SHA1，或沒有加鹽的 SHA256（`SEC-AUTH-012`）。
- [ ] JWT 有驗證簽章（Node 要用 `jwt.verify`，不能用 `jwt.decode`）、拒絕 `alg=none`、密鑰不是預設值、設有效期。
- [ ] Session Cookie 設 `HttpOnly; Secure; SameSite=Lax` 或更嚴；Token 不放在 `localStorage`。
- [ ] 憑證不放在 URL 的路徑或 query 裡。如果非放不可（Capability URL），登入頁要設 `Referrer-Policy: no-referrer`，而且**登入前不能顯示姓名、學號**。實戰案例：個人連結在登入前就顯示學生真實姓名。
- [ ] `return_to`／`redirect` 參數只接受同源白名單（Open Redirect，`SEC-INP-008`）；登入表單一律用 `method="post"`。實戰案例：HTML fallback 寫成 `method="get"`。
- [ ] 登出時後端要真的撤銷 Session，長效 Cookie 也要一起清除。
- [ ] **忘記密碼／驗證碼流程**：重設連結的 token 用安全亂數產生、設有效期限、用過即失效；重設密碼後撤銷這個帳號的所有 Session。產生或重送 OTP 的 API 回應裡**不能帶驗證碼本身**。
- [ ] 變更 Email、手機、密碼這類帳號關鍵資料時，要先重新驗證身分（輸入舊密碼或 OTP），並通知**原本**的 Email 或手機。
- [ ] 登入、註冊、忘記密碼都有速率限制，必要時加上 CAPTCHA（Supabase）；開啟 email 列舉防護（Firebase）；管理員帳號啟用 MFA。

### V06 資訊過度暴露與錯誤處理　`SEC-ACC-006`・`SEC-INP-004`・`SEC-CFG-004`・`SEC-AUTH-010`
- [ ] API 回應只帶前端需要的欄位，像 `password_hash`、`email`、內部 ID、整個 user 物件都不該出現。可以在 DevTools → Network 逐支檢查。
- [ ] 公開的 status、info、health 端點不揭露內部 URL、模型清單、即時負載或版本號。實戰案例：`/api/status` 被判為 PARTIAL。
- [ ] 錯誤頁只給使用者通用訊息，不出現 stack trace、SQL 或檔案路徑；詳細內容只寫進 log。
- [ ] Log 和 `console.log` 裡沒有密碼、Token 或 PII，build 時移除 `console.log`（CSA）。
- [ ] **版本庫裡不放使用者資料**：Bot 的聊天紀錄 JSON、使用者統計、受測者的影像和紀錄都應該放資料庫或私有儲存空間，並加入 `.gitignore`。涉及**兒少、醫療或研究受試者**的資料，絕對不可以放在 public repo，而且要符合 IRB 或家長同意的範圍。實戰案例：公開 repo 裡放了受測者的施測影像與紀錄；另一個 repo 根目錄放著實拍的個人財務文件。
- [ ] **已經 commit 的資料，只加進 `.gitignore` 沒有用**：`.gitignore` 只對還沒追蹤的檔案有效。用 `git ls-files -ci --exclude-standard` 列出「有列在 `.gitignore` 卻仍被追蹤」的檔案；要先 `git rm -r --cached <路徑>`，再用 `git filter-repo` 清掉歷史並 force push。清歷史之前，先把 repo 設為 private，因為 Fork 和別人的 clone 裡仍然有這些資料。實戰案例：`.gitignore` 已列出受測者資料夾，但裡面上千張照片早在加入前就被 commit，至今仍公開。

---

**本段完成條件**：三項都已在報告寫下證據與 PASS／FAIL／N/A／UNVERIFIED。完成後才讀 `3-abuse-supply-headers.md`。
