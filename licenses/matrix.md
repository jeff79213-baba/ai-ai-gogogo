# 授權對照表：商用白名單 / 黑名單

> 適用情境：影片要放上 YouTube、Facebook、Instagram、TikTok、Threads **並從中獲利**。

**一旦靠影片賺錢，就是商業使用。** 沒有模糊空間。

---

## ✅ 白名單（可商用）

| 環節 | 工具 / 模型 | 授權 | 備註 |
|---|---|---|---|
| 首幀生圖 | **FLUX.1 schnell** | Apache-2.0 | 注意：FLUX.1 **dev** 是非商用，別買錯 |
| 影片生成（免費）| **Wan 2.2** | Apache-2.0 | 全球可用，無地區限制 |
| 影片生成（付費）| **MiniMax H3 官方 API** | 官方商業授權 | 只走 API，不自行部署權重 |
| 台灣國語配音 | **BreezyVoice** | Apache-2.0 | MediaTek + NTU，台灣腔最佳 |
| 聲音複製 / 設計 | **VoxCPM2** | Apache-2.0 | 48kHz |
| 語音辨識 / 字幕 | **Whisper** | MIT | 可離線 |
| 音效 | **Freesound CC0** | CC0 | 需挑 CC0 項目 |
| 影片剪輯 | **OpenReel** | MIT | 瀏覽器版，無浮水印 |
| 轉逐字稿 | **Vibe** | MIT | 離線 |
| 錄螢幕 | **OpenScreen** | MIT | |
| 3D 場景預演 | **Blender** | GPL | 內部使用無限制 |

---

## ⛔ 黑名單（禁止用於營利）

| 項目 | 授權狀態 | 為什麼不能用 |
|---|---|---|
| **Qwen-Image 2.1** | 非商業 | 生圖品質好，但營利頻道不可用 |
| **Breeze TTS 2** | 非商業 | **注意：這與 BreezyVoice 是不同東西** |
| **Rescript** | PolyForm Noncommercial | 逐字稿剪輯，非商用 |
| 任何 **CC BY-NC** 的文件或素材 | 非商業 | 包括別人的教學文件 |
| 自行部署的 **MiniMax H3 權重** | 地區限制（排除美/歐/英/韓）| 雲端機房多位於排除區，風險自負 |

---

## ⚠️ 容易搞混的三組

### 1. Breeze TTS 2 ≠ BreezyVoice

| | Breeze TTS 2 | BreezyVoice |
|---|---|---|
| 來源 | MediaTek 較新模型 | MediaTek + NTU |
| 授權 | ❌ 非商業 | ✅ Apache-2.0 |
| 結論 | 不能用 | **用這個** |

### 2. FLUX.1 schnell ≠ FLUX.1 dev

| | schnell | dev |
|---|---|---|
| 授權 | ✅ Apache-2.0 | ❌ 非商業（需向 BFL 購買授權）|

### 3. 「開放權重」≠「可以自己跑」

MiniMax H3 有開放權重，但授權排除美國、歐盟、英國、南韓。
雲端 GPU 機房多數位於這些地區 → **自行部署可能違規**。
**要合法用 H3，只有走官方 API。**

---

## 平台政策（與授權是兩件事，但一樣會影響營利）

| 平台 | 額外義務 |
|---|---|
| YouTube | 需標示 AI 生成內容；另有「大量重複／模板化內容」政策 |
| Facebook / Instagram | Meta 的 AI 內容標示規則 |
| TikTok | AI 生成標籤 |
| Threads | 引流至變現仍屬商業使用 |

### 特別警告：不要做「量產型」影片

YouTube 的政策明確針對**大量、重複、模板化**的內容取消營利資格。

**因此本專案的設計原則：**
- 自動化只做「執行」（生圖、生成、剪接、品檢）
- **不做「選題與敘事」的全自動**
- 寧可每週 2–3 支有想法的高品質影片，也不要每月 60 支模板片

---

## 檢查方式

```bash
python licenses/check.py
```

會掃描設定檔中使用的模型，若出現黑名單項目就報錯並停止。
