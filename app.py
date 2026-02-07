# ==========================================
# 區塊 1：引入必要的工具包
# ==========================================
from flask import Flask, render_template, request, jsonify  # Flask 是網頁伺服器框架
import yfinance as yf  # 用來去 Yahoo Finance 下載股票數據
import pandas as pd    # 用來處理表格資料 (DataFrames)
import numpy as np     # 用來做數學運算
from datetime import datetime  # 用來處理時間格式

# 建立 Flask 應用程式
app = Flask(__name__)

# ==========================================
# 區塊 2：網頁路由 (決定網址連去哪裡)
# ==========================================

# 當使用者連線到首頁 (http://127.0.0.1:5000/) 時執行此函式
@app.route('/')
def index():
    # render_template 會去 'templates' 資料夾找 index.html 顯示給使用者
    return render_template('index.html')

# ==========================================
# 區塊 3：核心運算邏輯 (大腦)
# ==========================================

def calculate_ma_crossover(symbol, start_date, end_date, short_window, long_window, initial_capital=100000):
    """
    功能：執行「移動平均線交叉」策略的回測 (包含資料清洗)
    """
    try:
        # --- 1. 下載數據 ---
        stock = yf.download(symbol, start=start_date, end=end_date, progress=False)
        
        # 修正 yfinance 新版多層索引問題
        if isinstance(stock.columns, pd.MultiIndex):
            stock.columns = stock.columns.get_level_values(0)
            
        if stock.empty:
            return {"success": False, "error": "找不到股票數據，請檢查代碼"}

        # --- 2. 計算指標 ---
        stock['MA_short'] = stock['Close'].rolling(window=short_window).mean()
        stock['MA_long'] = stock['Close'].rolling(window=long_window).mean()
        
        # --- 3. 判斷買賣訊號 ---
        stock['Signal'] = 0
        stock.loc[stock['MA_short'] > stock['MA_long'], 'Signal'] = 1
        stock.loc[stock['MA_short'] < stock['MA_long'], 'Signal'] = -1
        
        # --- 4. 找出買賣點 ---
        stock['Position'] = stock['Signal'].diff()

        # --- 5. 模擬交易算錢 ---
        # initial_capital 由參數傳入，不再寫死
        cash = initial_capital
        shares = 0
        trades = []

        for date, row in stock.iterrows():
            if row['Position'] == 2 and cash > 0:
                shares = cash / row['Close']
                cash = 0
                trades.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'action': '買入',
                    'price': round(float(row['Close']), 2),
                    'shares': round(float(shares), 2),
                    'value': round(float(shares * row['Close']), 2) # 記錄買入時的總價值
                })
            elif row['Position'] == -2 and shares > 0:
                cash = shares * row['Close']
                shares = 0
                trades.append({
                    'date': date.strftime('%Y-%m-%d'),
                    'action': '賣出',
                    'price': round(float(row['Close']), 2),
                    'shares': 0,
                    'value': round(float(cash), 2)
                })

        # --- 6. 結算 ---
        final_value = cash if shares == 0 else shares * stock['Close'].iloc[-1]
        total_return = ((final_value - initial_capital) / initial_capital) * 100
        
        # ★★★ 關鍵修正：解決 NaN 錯誤 ★★★
        # 定義一個小幫手函數，把 NaN (無效值) 轉成 None (空值)
        def clean_data(series):
            return [x if pd.notna(x) else None for x in series]

        return {
            "success": True,
            "initial_capital": initial_capital,
            "final_value": round(float(final_value), 2),
            "total_return": round(float(total_return), 2),
            "trades": trades,
            "chart_data": {
                "dates": stock.index.strftime('%Y-%m-%d').tolist(),
                # 使用 clean_data 清洗數據，確保沒有 NaN
                "close": clean_data(stock['Close']),
                "ma_short": clean_data(stock['MA_short']),
                "ma_long": clean_data(stock['MA_long'])
            }
        }

    except Exception as e:
        print(f"錯誤: {e}")
        return {"success": False, "error": str(e)}
# ==========================================
# 區塊 4：接收網頁指令的窗口 (API)
# ==========================================

@app.route('/backtest', methods=['POST'])
def backtest():
    """
    功能：接收前端網頁按鈕傳來的資料，呼叫上面的計算函式
    """
    # 從網頁接收 JSON 格式的資料
    data = request.json
    
    # 檢查是否為新版 API 格式 (包含 'strategies' 列表)
    # 如果是舊版格式 (單一物件)，為了向下相容，將其包裝成單一策略的列表
    if 'strategies' not in data:
        strategies = [data]
    else:
        strategies = data['strategies']

    results = []
    portfolio_initial_capital = 0
    portfolio_final_value = 0
    
    # 遍歷每個策略進行回測
    for strategy in strategies:
        try:
            symbol = strategy.get('symbol')
            start_date = strategy.get('start_date')
            end_date = strategy.get('end_date')
            # 處理可能缺漏的參數，給予預設值
            short_window = int(strategy.get('short_window', 5))
            long_window = int(strategy.get('long_window', 20))
            initial_capital = float(strategy.get('initial_capital', 100000))

            # 執行回測 logic
            # 注意：這裡會呼叫現有的 calculate_ma_crossover，不需要修改核心算法
            result = calculate_ma_crossover(symbol, start_date, end_date, short_window, long_window, initial_capital)
            
            # 將輸入參數也附加到結果中，方便前端顯示
            result['symbol'] = symbol
            result['config'] = {
                'start_date': start_date,
                'end_date': end_date,
                'short_window': short_window,
                'long_window': long_window
            }

            # 只有成功的策略才加入總資產計算
            if result.get('success'):
                portfolio_initial_capital += result['initial_capital']
                portfolio_final_value += result['final_value']
            
            results.append(result)
            
        except Exception as e:
            # 若單一策略失敗，記錄錯誤但不中斷整個迴圈
            results.append({
                "symbol": strategy.get('symbol', 'Unknown'),
                "success": False,
                "error": str(e)
            })

    # 計算投資組合總報酬率
    if portfolio_initial_capital > 0:
        portfolio_return = ((portfolio_final_value - portfolio_initial_capital) / portfolio_initial_capital) * 100
    else:
        portfolio_return = 0

    # 回傳整合後的報告
    response = {
        "portfolio_summary": {
            "initial_capital": round(portfolio_initial_capital, 2),
            "final_value": round(portfolio_final_value, 2),
            "total_return": round(portfolio_return, 2),
            "strategy_count": len(results)
        },
        "individual_results": results
    }
    
    return jsonify(response)

# ==========================================
# 區塊 5：程式入口
# ==========================================

if __name__ == '__main__':
    # debug=True: 開發模式，程式碼修改後會自動重啟
    # port=5000: 網址會在 http://127.0.0.1:5000
    app.run(debug=True, port=5000)
