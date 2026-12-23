---
name: 資安互動手冊
description: 漫畫分鏡風格的互動教材
colors:
  ink: "#111111"
  page: "#ebe8e1"
  paper: "#ffffff"
  tone: "#d9d5cb"
  breach-red: "#c15040"
  blocked-blue: "#3e72b4"
  night: "#15171a"
typography:
  display: { fontFamily: "Noto Sans TC", fontWeight: 900 }
  body: { fontFamily: "Noto Sans TC", fontSize: "17px", lineHeight: 1.8 }
  code: { fontFamily: "Consolas, Menlo, monospace" }
---

# Design

適用 `docs/security-handbook.html`。

## 規則
- **一格一件事**：4px 墨線框、左上黑底說明框、對話框有尾巴。直角；只有對話框是圓角。
- **紅色只代表出事，藍色只代表擋下**（藍色另用於 hover、焦點框與術語問號）。結果一定同時用文字說明，不只靠顏色。
- **每課順序**：三格例子 → 白話講 → 動手示範 → 說明 → 怎麼驗證。
- **說明排版**：每段是 `.sec`，左欄標題、右欄內容，手機上下排。步驟用編號圓圈；並列重點用 `.kv`（粗體一行、解釋一行）；「怎麼驗證」用 `.vf` 灰底加方框。行內程式碼只用顏色和字體區分，不加底色。
- **第一次打開**（網址沒有 `#`、也沒看過導覽）先進 `#guide`。
- **人物**：Bob（短髮藍衣，試東西的人）、Alice（長髮，受害者）、你（捲髮眼鏡，開發者）。表情有 smirk、calm、worry、shock。
- **集中線**只畫在邊緣的細長三角形，不用放射狀寬色帶。
- **動態**照漫畫的語言：分格依閱讀順序切入、人物探頭、對話框彈出、出事時集中線衝入、示範結果像蓋章、人物偶爾眨眼（三次後停）。文字內容不做捲動淡入；尊重 prefers-reduced-motion。
- **深色模式**：頁面變暗，漫畫格維持紙面淺色。預設跟隨系統，導覽列按鈕可切換並記住選擇。
- 術語用粗體、虛線底線和藍色圓形問號，點一下顯示「是什麼、例子、你要做的」三段白話解釋與課程連結；同一份解釋列在「名詞小抄」。
- 模擬的內容要標明是示意或虛構資料。
