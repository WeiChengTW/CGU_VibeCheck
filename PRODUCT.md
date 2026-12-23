# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
delegated: 單一靜態 HTML 檔（`docs/security-handbook.html`），不用建置工具，雙擊就能開，也能直接發布成網頁。

## Users
會寫一點程式、常用 AI 協助開發、沒有資安背景的大學生。用自己的筆電或手機，照自己的速度一課一課看。

## Product Purpose
讓同學真的理解攻擊怎麼發生，進而能自己預防，並回去檢查自己的專案。成功的樣子：看得懂原理、願意繼續看下去、看完會動手檢查自己的作品。

## Positioning
每個知識點都能當場操作並看到結果。SQL 注入跑在真的 SQLite 上，掃描器用的是本專案的真規則。

## Capabilities and Constraints
- 網頁版共 31 課（第 0–30 課），對應檢查清單 V01–V14；最初由 `docs/security-handbook.md` 改寫，之後直接改 HTML，兩份不會自動同步。
- 「漏洞商店」（`#shop`）是綜合練習：7 關都對應既有課程，假後端寫在同一個檔案裡，防護開關切換有洞與正確的寫法。
- 每一課都要有例子和互動示範；專有名詞第一次出現時要解釋。
- 所有示範只在使用者的瀏覽器裡執行，不連到真實目標。
- 介面使用繁體中文。

## Evidence on Hand
Veracode、USENIX Security 2025、CISA、OWASP 等來源，連結都在手冊內文。實戰案例必須去識別化。不得捏造統計、證言或案例；示範資料要標明是虛構的。

## Product Principles
- 先讓人看到事情發生，再解釋為什麼。
- 用日常的話；非用不可的術語要當場解釋。
- 不嚇人，也不耍帥：這些錯誤每個人都會犯，也都改得掉。
- 示意和實際執行要分清楚，不把模擬說成真的。

## Accessibility & Inclusion
不能像教科書、駭客電影、公司內訓，也不能幼稚。手機可用、鍵盤可操作，不只靠顏色表達結果。
