# AI 短片自動化：先體檢，再開工

給任何人用的 AI 短片生產線。**它不先教你怎麼做，它先看你這台電腦能做到什麼。**

---

## 這是什麼

一套「**診斷 → 推薦 → 生產**」的流程，設計成讓 AI agent 直接讀、直接執行。

你只要把這個網址貼給 agent：

```
https://github.com/jeff79213-baba/ai-ai-gogogo
```

然後說一句：

> 照這個 repo 幫我看看這台電腦怎麼做 AI 短片

它會：

1. 讀 `AGENTS.md` 的鐵則
2. 跑 `diagnose/detect.py`，偵測這台電腦的規格（**唯讀，不裝任何東西**）
3. 產出一份「體檢報告 + 推薦方案 + 安裝清單」
4. **等你說「可以」**，才開始安裝

---

## 為什麼要先體檢

同樣的流程，在一台有 RTX 4090 的電腦和一台十年文書機上，該做的事完全不同。

| 你的電腦 | 建議路線 | 生成在哪跑 |
|---|---|---|
| 沒有獨顯 / 記憶體 <16GB | Tier 0 全雲端 | 100% 雲端 GPU |
| 沒有獨顯 / 記憶體 ≥16GB | Tier 1 混合 | 雲端生成、本機後製 |
| 8–12GB 顯卡記憶體 | Tier 2 部分本機 | 配音+首幀本機、影片雲端 |
| 16GB 顯卡 + 32GB RAM | Tier 3 大部分本機 | 大部分本機 |
| 24GB+ 顯卡 + 64GB RAM | Tier 4 全本機 | 全本機 |

不是每個人都需要買顯卡。**很多情況下你根本不需要。**

---

## 三個入口

| 你是誰 | 怎麼開始 |
|---|---|
| **有 AI agent** | 貼上面的網址給它，說「幫我體檢」 |
| **想自己跑** | 下載 repo，執行 `python diagnose/detect.py` |
| **要一行安裝** | 見下方 |

### 一行安裝（Windows）

```powershell
irm https://raw.githubusercontent.com/jeff79213-baba/ai-ai-gogogo/main/install.ps1 | iex
```

---

## 三條路線（可隨時切換）

| | 路線 A<br>免費自架 | 路線 B<br>便宜 API | 路線 C<br>頂級 API |
|---|---|---|---|
| 做法 | 雲端免費 GPU + 開源模型 | 付費 API，較小版本 | 付費 API，最強版本 |
| 一支 30 鏡短片 | **約 NT$0–10** | **約 NT$57–189** | **約 NT$662–3,733** |
| 適合 | 產量大、能等 | **每月 1–5 支** | 重要作品 |

**路線不是選一個鎖死。** 任何平台都可能漲價、下架、停權，
所以每條路線都設有備援，出問題時改設定就能切換。

- 完整比較與備援方案 → [`docs/routes.md`](docs/routes.md)
- 註冊、儲值、取金鑰步驟 → [`docs/getting-started-platforms.md`](docs/getting-started-platforms.md)

> 本專案所有金額以**台幣**標示（美金放括號對照），換算基準 1 美金 ≈ 31.5 台幣。

---

## 這個 repo 不會做什麼

- ❌ 不會自動幫你買雲端算力
- ❌ 不會把金鑰寫進檔案
- ❌ 不會在沒有你同意時安裝任何東西
- ❌ 不會產生「量產型」影片（平台會判定抄襲／重複內容而取消營利）

---

## 商用與授權

本專案**只使用可商用的模型與工具**，並在 `licenses/matrix.md` 列出白名單與黑名單。

若你的影片要在 YouTube、Facebook、Instagram、TikTok、Threads 上營利，請**只用白名單內的組合**。

---

## 目錄

```
README.md              你現在看的這份
AGENTS.md              agent 的鐵則（最重要）
install.ps1            一行安裝
diagnose/
  detect.py            硬體唯讀偵測
  decision.md          決策樹：規格 → 分級 → 推薦（含路線備援）
  report.md            體檢報告模板
profiles/              每個分級的詳細方案
licenses/
  matrix.md            商用白名單 / 黑名單
docs/
  routes.md            三條路線比較、台幣價格、出事時的備援
  getting-started-platforms.md  各平台註冊、付費、取金鑰
```

---

## 授權

本 repo 的程式碼與文件由本專案自行撰寫，採 MIT 授權。
