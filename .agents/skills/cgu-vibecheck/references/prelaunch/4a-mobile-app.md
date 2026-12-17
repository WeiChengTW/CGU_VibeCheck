# 段 4a：手機 App（V13，有 App 才做）

**什麼時候做**：專案裡有 Android（`AndroidManifest.xml`、`build.gradle`）、iOS（`Info.plist`、`.xcodeproj`）、Flutter（`pubspec.yaml`）、React Native／Expo（`app.json`、`app.config.js`）。沒有的話這段整段判 `N/A`，直接讀下一段。

App 的後端一樣要跑完 V01–V12。這段只檢查**裝在使用者手機上的那一半**。

每一項都要在報告寫下：**怎麼驗、看到什麼（證據）、PASS／FAIL／N/A／UNVERIFIED**。**標 PASS 一定要附出處**：實際讀過的 `檔案路徑:行號`，或指令與輸出摘要；沒讀到相關程式碼、沒跑過驗證，就只能標 `UNVERIFIED`，不可以標 PASS。

### V13 手機 App　OWASP MASVS（`MASVS-STORAGE`・`NETWORK`・`PLATFORM`・`CODE`・`PRIVACY`）
- [ ] **App 裡的東西都會被拆出來看**：APK／IPA 能反編譯，混淆（R8、ProGuard）也擋不住字串。付款金流的 salt、第三方 SDK 的 secret、OpenAI 等 LLM 金鑰一律放在後端，由 App 呼叫自己的後端轉發；原本該由伺服器對伺服器呼叫的 API，不能改成從 App 直接呼叫。Flutter 打包進 `assets/` 的 `.env`、Expo 的 `EXPO_PUBLIC_*` 都是公開的。驗證方式：
  ```powershell
  jadx -d out app-release.apk    # 或 apktool d app-release.apk
  Get-ChildItem out -Recurse -File | Select-String -Pattern "sk-|AKIA|secret|service_role" -List
  ```
- [ ] **後端不相信 App**：價格、角色、點數、是否付款都由伺服器決定；App 送來的值只當請求。V02、V03 對 App 呼叫的每支 API 一樣要做。
- [ ] Token 和個資存在 iOS Keychain／Android Keystore（Flutter 用 `flutter_secure_storage`，Expo 用 `expo-secure-store`），**不存** `UserDefaults`、`SharedPreferences`、`AsyncStorage` 或一般檔案。
- [ ] **只走 HTTPS，憑證驗證不能關**：Android 不設 `android:usesCleartextTraffic="true"`，iOS 不開 `NSAllowsArbitraryLoads`；Flutter 的 `badCertificateCallback` 不能回傳 `true`，Android WebView 的 `onReceivedSslError` 不能呼叫 `handler.proceed()`。處理金流或醫療資料的 App 再考慮 Certificate Pinning，並先想好憑證更換時怎麼更新 App。
- [ ] **Release 版**：`android:debuggable` 不是 `true`；`android:allowBackup="false"`，或用備份規則排除 Token 與個資；log 不印 Token、個資（Release 移除 `Log.d`／`print`）。
- [ ] 權限只要用得到的：逐條檢查 `AndroidManifest.xml` 的 `uses-permission` 和 `Info.plist` 的 `NS*UsageDescription`，拿掉沒用到的定位、通訊錄、相機、麥克風權限。
- [ ] **Deep link 和 WebView 的參數也是使用者輸入**：從 deep link 拿到的 URL 不能直接丟進 WebView 載入；WebView 載入外部內容時不開 `addJavascriptInterface`／JS bridge；Android App Links 設 `autoVerify="true"`，避免被別的 App 攔截。
- [ ] Google Play「資料安全性」表單和 App Store 隱私標籤，跟 App 實際收集、分享的資料一致。

---

**本段完成條件**：V13 已在報告寫下證據與 PASS／FAIL／N/A／UNVERIFIED。完成後讀 `4b-infra-ops.md`（正式部署必做；全代管平台判 N/A），再讀 `5-verdict-and-sources.md`。
