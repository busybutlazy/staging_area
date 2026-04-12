# CLAUDE.md

## 專案名稱
STAGING_AREA

## 專案目標
建立一個給我自己使用的跨裝置網頁工具，讓不同電腦與作業系統之間，可以方便地傳遞文字訊息與檔案。

主要使用情境：
- Mac 傳訊息或檔案到 Windows / Linux
- Windows 傳檔案到 Mac
- 在同一區域網路內快速交換資訊

## 目前階段
目前是 MVP 階段，先完成最小可用版本。

## MVP 功能範圍
- 顯示訊息列表
- 發送文字訊息
- 上傳檔案
- 顯示檔案列表
- 下載檔案
- 使用者登入(僅一組使用者帳號密碼)


## 暫不處理的功能
- 多帳號登入
- 權限系統
- 多房間聊天室
- 雲端同步
- 加密傳輸優化
- 推播通知
- NAT 穿透
- 大規模重構

## 技術方向
- Docker
- frontend: React + Vite
- backend: FastAPI
- message storage: SQLite
- file storage: local folder under `storage/uploads/`

## 開發規則
- 使用 Docker 作為開發、測試與執行環境
- 除了基本檔案檢視與 git 操作外，執行專案相關指令時應優先使用 Docker
- 前後端皆應可透過 Docker 啟動
- 在專案最開始訂定不同phase與每個 phase 的完成條件
- 每完成一個 phase 或一個明確功能里程碑後，利用commit skill 建立一次 git commit
- 先做簡單、可用、容易理解的版本
- 優先維持清楚的前後端分層
- 各項功能盡量模組化，以利未來擴充
- 修改時盡量小步前進
- 除非明確要求，否則不要新增額外框架

## 路徑責任
- `frontend/`：前端頁面與互動
- `backend/`：API、資料儲存、檔案處理
- `storage/uploads/`：上傳檔案存放位置
- `tests/`：測試
- `scripts/`：開發輔助腳本

## 預設工作流
當需求涉及新功能或大範圍修改時，預設依照以下順序執行：
1. schema_designer
2. backend_builder
3. frontend_builder
4. test_builder
5. reviewer

若 schema 尚未明確，不要直接開始實作。
若 reviewer 發現重大問題，先修正後再結束。


## 完成任務時的回覆格式
每次完成修改後，請回覆：
1. changed files
2. run commands
3. known limitations

## 完成定義
任務完成前，至少必須滿足：
- Docker compose 可成功啟動主要服務
- backend 健康檢查可正常回應
- frontend 頁面可正常開啟
- 必要 lint / test 通過
- 最終回覆需包含：
  1. changed files
  2. run commands
  3. known limitations

## 特別注意
- 不要讀取 `.env`、`secrets/` 或其他敏感資料
- 不要隨意修改與當前任務無關的資料夾
- 不要把暫時性測試碼留在正式程式中

## 自動化邊界
- 不要自行新增超出 MVP 的功能
- 不要在未確認 schema 前自行擴張 API
- 不要大幅重構與當前任務無關的程式碼
- 除非明確要求，否則不要修改 .claude/ 設定與 hooks

## 語言規則
- 所有對使用者的說明、摘要、結論，一律使用繁體中文
- 程式碼、檔名、API path、套件名稱可保留英文