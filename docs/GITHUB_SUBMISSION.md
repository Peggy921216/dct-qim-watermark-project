# GitHub 上傳與繳交

## 1. 建立儲存庫

登入自己的GitHub，建立空白Repository，建議名稱`dct-qim-watermark-project`。課程私人繳交可選Private。保持空白，不另外初始化README或gitignore，避免與本專案重複。

## 2. 上傳完整專案

解壓下載包，在包含README.md、watermark_project.py、images的那一層開PowerShell。完整結果有較多檔案，建議使用Git上傳。把下面網址換成剛建立儲存庫的實際網址，不能提交範例網址。

```powershell
git init
git add .
git commit -m "Submit DCT-QIM watermark project with reproducible results"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/dct-qim-watermark-project.git
git push -u origin main
```

首次使用Git可能需要設定自己的user.name和user.email，再重新commit；push時依Git提示登入自己的帳號。也可用GitHub Desktop加入此本機資料夾，再發布至自己的帳號。

## 3. 檢查內容

README圖表應正常顯示；reports內有PDF、PPTX、影片與字幕；results_real內保留metrics.csv、settings.json及完整圖；verification內有實際驗證紀錄。SHA256SUMS可核對檔案，重新產生的計時值不需要與原機完全相同。

## 4. 授權教師與提交

若Private，在儲存庫設定的存取管理中邀請教師GitHub帳號，並確認邀請已接受。最後繳交網址格式為`https://github.com/你的帳號/儲存庫名稱`。此下載包本身不是已發布的Repository URL。

## 規格對照

| 課程規格 | 對應資料 |
|---|---|
| 研究目的、文獻、架構、方法、成果、限制 | README.md |
| 程式、核心演算法、設計與本人貢獻 | watermark_project.py、docs/METHOD.md、docs/CONTRIBUTIONS.md |
| 安裝、版本、測試輸入、預期輸出 | README.md、requirements-verified.txt、test_project.py、verification |
| 圖表、測試紀錄與報告影片一致 | results_real、results、verification、reports |
| 實際繳交版本與權限 | 自己建立的Repository URL；Private需邀請教師 |
