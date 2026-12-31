# DCT 量化浮水印：影像竄改定位與 JPEG 影響分析

高等密碼學期末專題｜M1511457 方姵驊

以九張實際圖片實作 DCT-QIM 浮水印嵌入、驗證與 8×8 區塊定位，研究畫質、正常 JPEG 誤判及局部修改定位的取捨。儲存庫附原始程式、540 筆量測、完整輸出、分析程式、測試及報告影片。

## 一、介紹

### 研究背景、問題與目的

影像傳輸可能經過正常 JPEG 壓縮，也可能被局部修改。本專題希望區分正常處理與內容變動，並指出被修改的位置。

1. 增加量化步長是否降低嵌入後畫質？
2. 正常 JPEG 壓縮造成多少區塊誤判？
3. 局部遮蓋與棋盤貼入，在壓縮前後是否能有效定位？

目的為建立可重現的實驗流程，以統計指標及定位圖共同評估上述問題。

### 參考文獻與實作範圍

- Amrullah & Ernawan, *Semi-Fragile Image Watermarking Using Quantization-Based DCT for Tamper Localization*, Computers, Materials & Continua 86(2), 2026. DOI: [10.32604/cmc.2025.069229](https://doi.org/10.32604/cmc.2025.069229)。提供半脆弱 DCT 浮水印及定位的研究背景；本程式未實作該文的 AV、CM 與鄰域修正。
- Chen & Wornell, *Quantization Index Modulation: A Class of Provably Good Methods for Digital Watermarking and Information Embedding*, IEEE Transactions on Information Theory 47(4), 1423–1443, 2001. DOI: [10.1109/18.923725](https://doi.org/10.1109/18.923725)。作為 QIM 概念來源。

本專題是簡化的教育用 DCT-QIM 基準實作與評估，沒有宣稱完整重現第一篇論文，亦未提出新的認證或加解密協議。[本人貢獻及 AI 協作說明](docs/CONTRIBUTIONS.md)。

## 二、方法

### 系統架構

輸入圖片 → 灰階與尺寸對齊 → 8×8 分塊 → 正交 DCT → 四個 AC 係數 QIM → 反 DCT → PNG 儲存並重讀 → 正常／修改／JPEG 情境 → 位元比較 → 區塊定位 → CSV 與圖表。

每個區塊在零起始座標 `(1,2)、(2,1)、(2,2)、(1,3)` 各嵌入一位。量化係數為：

```text
c' = delta * [2 * round((c/delta - b)/2) + b]
b_hat = round(c'/delta) mod 2
```

`round` 對應 NumPy `rint`（正中間取偶數）。反變換後取整及裁切至 0–255；驗證使用實際存檔讀回影像。一位不符就標記該區塊（`min_mismatches=1`）。`seed=2026` 只控制可重現序列，不是密碼學安全金鑰。

[完整資訊隱藏設計、真值與指標定義](docs/METHOD.md)。

### 目錄與技術成果

| 路徑 | 內容 |
|---|---|
| `watermark_project.py` | 嵌入、讀取、定位、情境生成及指標的核心程式 |
| `test_project.py` | PNG 往返、序列不符、真值邊界、已知混淆矩陣及非法輸入測試 |
| `images/` | 九張實際輸入圖及來源說明 |
| `results_real/` | 原始 540 筆 `metrics.csv`、`settings.json` 與完整輸出圖 |
| `scripts/` | 統計、遮罩與量測核對、環境記錄工具 |
| `results/analysis/` | 宏平均表、JSON、統計圖 |
| `results/figures/` | 報告中的實際圖像案例 |
| `verification/` | 本次實際測試與資料核對紀錄 |
| `docs/` | 方法、本人貢獻、重現與提交說明 |
| `reports/` | Word、10頁PDF、13頁PPTX、5分鐘MP4與字幕 |

### 安裝與執行

語言為 Python。**本次驗證的實際版本**見 [驗證環境](verification/validation_environment.json) 及 [鎖定套件](requirements-verified.txt)。原始實驗僅在設定檔記錄 NumPy 2.6.0，其餘原機版本及硬體未記錄；本次環境不是原始測量環境。建議 Python 3.11 或更新版本。

Windows PowerShell，在本專案根目錄執行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-verified.txt
.\.venv\Scripts\python.exe -m unittest -v test_project
.\.venv\Scripts\python.exe scripts/verify_results.py
.\.venv\Scripts\python.exe scripts/analyze_results.py --csv results_real/metrics.csv --out results/analysis
```

若要另行記錄自己的執行環境，可執行 `python scripts/capture_environment.py`，輸出 `verification/local_environment.json`。

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-verified.txt
.venv/bin/python -m unittest -v test_project
.venv/bin/python scripts/verify_results.py
.venv/bin/python scripts/analyze_results.py --csv results_real/metrics.csv --out results/analysis
```

重新跑九張圖片（另存資料夾以保留原始證據）：

```powershell
.\.venv\Scripts\python.exe watermark_project.py --input images --out results_rerun --seed 2026 --deltas 16 24 40 --qualities 95 85 75 --min-mismatches 1
```

預期輸出 540 列量測、設定檔、27 個影像／步長資料夾、各情境接收圖／真值／預測圖，以及指定情境的比較圖。時間量測依電腦負載及環境變動；不同套件版本也可能影響 JPEG 或浮點邊界，請保存新設定與環境再比較，不覆寫原始資料。

不指定 `--input` 可用程式產生的三張示範圖測試（不屬於本報告九張圖片的實驗）：

```powershell
.\.venv\Scripts\python.exe watermark_project.py --out results_demo
```

若 Windows 顯示「Python was not found」，需先安裝 Python 並啟用 PATH，再開新的 PowerShell；之後全程可使用上面的虛擬環境完整路徑。

## 三、實驗結果

### 實驗設定與統計單位

九張圖，七張 512×512、兩張牆面 440×440；三個量化步長 16／24／40；20 個情境包含 clean、三種 JPEG、兩種修改及兩種指定面積，並比較修改後再壓縮。共 9×3×20=540 筆。

畫質每步長只有九個獨立觀測，從 `clean` 各取一次，避免重複計入 20 個情境。定位與 FPR 按每張圖等權宏平均。指定 5%／15% 是目標矩形面積，實際改變比例見 CSV 的 `actual_edited_fraction`。

### 主要量測

| 步長 | 平均PSNR（dB） | 平均SSIM | 正常JPEG75平均FPR |
|---|---:|---:|---:|
| 16 | 40.297 | 0.9606 | 0.2478% |
| 24 | 36.760 | 0.9199 | 0.1600% |
| 40 | 32.266 | 0.8286 | 0.2441% |

![嵌入畫質](results/analysis/quality.png)

![正常JPEG誤判](results/analysis/jpeg_fpr.png)

Δ=16、指定15%遮蓋的平均F1=0.9554、Recall=0.9149；指定15%棋盤貼入的平均F1=0.9651，貼入後JPEG85為0.9629。

![定位比較](results/analysis/detection.png)

### 定位案例與限制

圖中依序為原圖、浮水印圖、接收圖、修改真值及預測標記。真值的白色表示實際修改像素；預測的紅色表示偵測區塊。

![人物遮蓋定位](results/figures/typical_cover.png)

人物 Δ=16、指定15%遮蓋的**單圖**F1=0.9454、FPR=0，與前述九張宏平均不同。

![較差案例](results/figures/failure.png)

建築 Δ=40、5%棋盤貼入後JPEG75：TP=204、FP=80、FN=21、TN=3791；F1=0.8016，Accuracy=0.9753。平均值與高Accuracy不能代表每張圖片都成功。

### 測試與驗證紀錄

- [功能測試紀錄](verification/unit_tests.txt)
- [全部540筆接收圖、真值、預測及混淆矩陣核對](verification/validation.json)
- [統計重建紀錄](verification/analysis_log.txt)
可執行 `python scripts/verify_integrity.py` 核對打包檔案是否變動（若刻意修改文件或重建統計，對應雜湊變動屬正常）。

- [檔案SHA-256清單](verification/SHA256SUMS.txt)

圖表、CSV、報告及影片使用同一組 `results_real` 實測資料。`scripts/verify_results.py` 會從接收PNG重新偵測，核對每一張預測圖與CSV計數；這是功能與資料一致性驗證，不等同安全性證明。

## 四、結論與討論

增加候選量化步長會降低平均畫質，但不保證所有 JPEG 條件的誤判都改善；本次 Δ=16 畫質較佳，Δ=24 在 JPEG75 的平均誤判最低。局部修改多數可定位，仍有漏判與個別較差案例。

資料僅九張、修改位置固定，未評估旋轉／縮放／裁切同步問題。每區塊四位的局部檢查不提供 MAC、簽章或加密，也沒有密碼學不可偽造性保證。後續可增加圖片、修改位置及重複試驗，觀察參數選擇的穩定性。

## 報告、簡報與影片

- [書面報告PDF（10頁）](reports/technical_report.pdf)／[Word原稿](reports/technical_report.docx)
- [PowerPoint（本次上傳的13頁版本）](reports/presentation.pptx)
- [成果影片（5分鐘，1080p，內嵌字幕）](reports/presentation_video.mp4)／[字幕SRT](reports/video_subtitles.srt)

若GitHub不直接播放MP4，可開啟檔案後下載觀看。上述為儲存庫內相對連結；若另上傳影片平台，可把實際可供教師觀看的網址補在此處。

## 繳交版本

依 [GitHub 上傳與繳交步驟](docs/GITHUB_SUBMISSION.md) 建立儲存庫，再提交實際 Repository URL。私人儲存庫需邀請教師帳號並確認已接受邀請。

