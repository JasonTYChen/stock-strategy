# 部署教學：將 Stock Strategy 部署至 Netlify

本指南將教您如何將這個 Flask 應用程式部署到 Netlify 雲端平台。

## 前置準備
1. 擁有 **GitHub** 帳號。
2. 擁有 **Netlify** 帳號 (可使用 GitHub 登入)。
3. 確認專案中包含以下檔案 (我已為您建立)：
    - `netlify.toml`
    - `requirements.txt`
    - `runtime.txt`
    - `netlify/functions/api.py`

## 步驟一：上傳程式碼到 GitHub
1. 在 GitHub 上建立一個新的 Repository (例如命名為 `stock-strategy`)。
2. 將本地端的程式碼推送到 GitHub：
   ```bash
   git init
   git add .
   git commit -m "Initial commit for Netlify deployment"
   git branch -M main
   git remote add origin https://github.com/您的帳號/stock-strategy.git
   git push -u origin main
   ```

## 步驟二：在 Netlify 上進行部署
1. 登入 [Netlify](https://app.netlify.com/)。
2. 點擊 **"Add new site"** -> **"Import from existing project"**。
3. 選擇 **GitHub**。
4. 授權 Netlify 存取您的 GitHub，並選擇剛才建立的 `stock-strategy` Repository。
5. **設定 Build Settings**：
    - Netlify 會自動讀取 `netlify.toml`，正常來說您**不需要**手動修改任何欄位。
    - 確認 **Build command** 為 `pip install -r requirements.txt` (或是空白，因為我們主要依賴 Functions)。
    - 確認 **Publish directory** 為 `.` (當前目錄)。
6. 點擊 **"Deploy site"**。

## 步驟三：等待部署完成
- Netlify 會開始建置您的專案。
- 由於此專案使用了 Python 套件 (Pandas, Yfinance)，安裝過程可能會花費幾分鐘。
- 部署完成後，您會獲得一個網址 (例如 `https://stock-strategy-xyz.netlify.app`)。
- 點擊該網址，您的投資組合回測系統就上線了！

## 常見問題與限制
- **Timeout 錯誤**：Netlify Functions (免費版) 執行時間限制為 **10 秒**。若回測時間範圍過長或下載數據太慢，可能會看見 Timeout 錯誤。建議縮短回測區間。
- **冷啟動 (Cold Start)**：一段時間沒人使用後，第一次存取會比較慢 (約 3-5 秒)，這是正常的 Serverless 特性。
