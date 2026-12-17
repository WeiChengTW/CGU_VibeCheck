# 貢獻指南

歡迎補充檢查項目、修正掃描規則或回報誤報。

## 加一條檢查項目

1. 放進 `.agents/skills/cgu-vibecheck/references/prelaunch/` 對應的段落（V01–V12），格式照現有的 `- [ ] ...`。
2. 寫成**能驗證**的句子：做什麼、怎麼確認，不要只寫「注意安全」。
3. 有對應的 `SEC-*` 編號就標上；新的出處加到 `5-verdict-and-sources.md` 的來源對照表。
4. 要加進模式 B 的正式目錄（`catalog.json`，有 `SEC-*` 編號與 schema）時，照 `references/checklist-extension-guide.md`。
5. 實戰案例**一律去識別化**：不寫 repo 名稱、人名、帳號、網址、金鑰片段。

## 改掃描規則（`scripts/prelaunch_scan.py`）

- 只用標準庫。
- 每條新規則都要在 `--self-test` 加一個會命中的樣本，誤報修正則加一個**不該**命中的樣本。
- 不要寫會回溯爆炸的 regex（例如 `\s*[:=\s]\s*` 這種重疊量詞），改用有上限的 `[\s:=]{1,10}`。
- 會印出金鑰的規則，輸出必須遮罩。

## 送出前

```bash
python .agents/skills/cgu-vibecheck/scripts/validate_catalog.py
python .agents/skills/cgu-vibecheck/scripts/prelaunch_scan.py --self-test
python .agents/skills/cgu-vibecheck/scripts/prelaunch_scan.py .
```

三個都要通過（最後一個是 BLOCK 0）。CI 會在每個 PR 重跑一次。一個 PR 只做一件事，說明寫清楚「原本的問題」和「怎麼修」。

## 回報漏洞

請看 [SECURITY.md](SECURITY.md)，不要開公開 Issue。
