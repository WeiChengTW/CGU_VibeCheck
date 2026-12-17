# 段 1：金鑰、授權、IDOR（V01–V03）

每一項都要在報告寫下：**怎麼驗、看到什麼（證據）、PASS／FAIL／N/A／UNVERIFIED**。**標 PASS 一定要附出處**：實際讀過的 `檔案路徑:行號`，或指令與輸出摘要；沒讀到相關程式碼、沒跑過驗證，就只能標 `UNVERIFIED`，不可以標 PASS。以下的 `<staging>` 一律代換成你自己的測試網址。

> V01–V03 任一項沒有實測證據就是 No-Go。

### V01 金鑰與機密外洩　`SEC-SUP-007`・`SEC-INP-006`・`SEC-CFG-005`
- [ ] 版本庫和 Git 歷史裡都沒有金鑰（`0-scan.md` 的掃描結果無 BLOCK）。如果曾經 commit 過，**一律先撤銷再換新金鑰**，只把它從歷史刪掉沒有用。
- [ ] `.env` 已列在 `.gitignore`，只 commit `.env.example`。
- [ ] **AI Agent／工具的工作區不要整包 commit**：`models.json`、`auth-profiles.json`、`identity/`、`sessions/`、`run_*.sh` 裡常放著金鑰、私鑰和對話紀錄。實戰案例：一個 private repo 中一次掃出 5 組 LLM／雲端金鑰和 1 把裝置私鑰。
- [ ] **private repo 不等於安全**：協作者、被盜的 token、Fork 和 CI log 都看得到。金鑰一律放環境變數或 Secret Manager。
- [ ] GitHub 每個 repo 都開啟 **Secret Protection 與 Push protection**（Settings → Code security），金鑰在 push 時就會被擋下。實戰案例：42 個 repo 中有 19 個沒開，連 public repo 都有。
- [ ] 前端公開前綴（`NEXT_PUBLIC_`、`VITE_`、`REACT_APP_`、`EXPO_PUBLIC_`）底下**沒有**任何機密。呼叫 LLM、金流、寄信的 API 一律經過自己的後端代理。
- [ ] 打開 DevTools → Sources，搜尋打包後的 Bundle：裡面沒有 `sk-`、`service_role`、私鑰；正式環境也不提供 `.map` 檔。
- [ ] 回應內容不洩漏金鑰的提示資訊。實戰案例：`/api/env` 回傳 `keyHint`（金鑰末 4 碼），被判為 FAIL。
- [ ] 正式環境的機密放在 Secret Manager 或平台的 Secret 設定裡，不寫在 Cloud Functions 或容器的明文環境變數。實戰案例：共用容器內的 env 可以直接讀到 LLM Key。

### V02 授權一定要在伺服器端檢查　`SEC-ACC-001`・`SEC-ACC-007`・`SEC-ACC-010`
這是 AI 最常漏的一項：頁面把按鈕藏起來了，但 API 本身沒有擋。
- [ ] 不帶 Cookie／Token 直接打每支 API，都回 `401`：
  ```powershell
  curl.exe -s -o NUL -w "%{http_code}`n" https://<staging>/api/<每支端點>
  ```
- [ ] 用一般使用者的身分打管理員 API，回 `403`。不能只靠前端路由守衛或隱藏的選單。
- [ ] 寫入 API 只接受白名單欄位。對 `PATCH /api/me` 多送一個 `{"role":"admin"}`，角色不能因此改變（Mass Assignment）。
- [ ] 前端**不直接連資料庫**（CSA）。用 BaaS 的話，所有權限都要由 RLS／Rules 擋住，見 V03。
- [ ] Webhook（金流、GitHub、LINE 等）有驗證簽章，偽造的請求會被拒絕（`SEC-ACC-010`）。

### V03 資料擁有權（IDOR／RLS）　`SEC-ACC-002`
- [ ] **雙帳號實測**：A 建立一筆資料；B 拿 A 的 ID 去讀、改、刪，都應該回 `403` 或 `404`：
  ```powershell
  curl.exe -s -o NUL -w "%{http_code}`n" -b "session=<B_SESSION>" https://<staging>/api/items/<A_ID>
  curl.exe -s -o NUL -w "%{http_code}`n" -X DELETE -b "session=<B_SESSION>" https://<staging>/api/items/<A_ID>
  ```
- [ ] **Bot 的群組／聊天室 ID 也是物件 ID**：前端（LIFF）傳來的 `group_id`、`chat_id`、`room_id`，後端要確認目前登入的使用者真的是那個群組的成員，才能讀寫裡面的資料。只驗證「這個人有登入」不夠。實戰案例：記帳 Bot 的 API 有驗 LINE 身分，卻直接用網址上的 `chat_id` 讀改刪，任何知道群組 ID 的人都能動整本帳。
- [ ] 後端查詢都帶上擁有者條件（`WHERE owner_id = :current_user`），不能只用 ID 查。列表類 API 也不能列出別人的資料。
- [ ] **Supabase**：每張 public 資料表都已啟用 RLS，而且沒有 `true` policy（公開唯讀表除外）：
  ```sql
  select tablename from pg_tables where schemaname = 'public' and not rowsecurity;          -- 應為空
  select tablename, policyname, cmd from pg_policies
   where schemaname = 'public' and (qual = 'true' or with_check = 'true');                 -- 逐條確認
  ```
  再用 anon key 直接打 REST API，私有資料表應該拿到空陣列或被拒絕：`curl.exe -s "https://<proj>.supabase.co/rest/v1/<table>?select=*&limit=1" -H "apikey: <ANON_KEY>"`
- [ ] **用 ORM 或 CMS 建表時（Payload、Prisma、Drizzle、手寫 migration）**：直接在 Supabase `public` schema 建立的表**預設沒有 RLS**，但 Data API 仍會暴露它們。migration 裡要明確寫 `ENABLE ROW LEVEL SECURITY`，或把該 schema 從 API 的暴露清單移除。實戰案例：一個 CMS 專案的 migration 全部沒有啟用 RLS。
- [ ] **Firebase**：Firestore 以 production mode 建立；Storage 預設 `allow read, write: if false;`；讀取非公開資料要求已驗證的帳號；Rules 有 Emulator 單元測試。
- [ ] 多租戶容器或沙盒：跨使用者隔離要用白箱方式核對 `SEC-SUP-009`～`012`、`SEC-LLM-011`（見 `../audit-sop.md` 步驟 3.2）。

---

**本段完成條件**：三項都已在報告寫下證據與 PASS／FAIL／N/A／UNVERIFIED。完成後才讀 `2-injection-auth-exposure.md`。
