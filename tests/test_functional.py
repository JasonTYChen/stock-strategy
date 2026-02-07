import pytest
import json
from datetime import datetime, timedelta

def test_home_page(client):
    """
    Test 1: 首頁測試
    """
    response = client.get('/')
    assert response.status_code == 200
    # 檢查是否包含標題或關鍵字
    assert b"Stock Strategy" in response.data or b"\xe6\x8a\x95\xe8\xb3\x87\xe7\xb5\x84\xe5\x90\x88" in response.data 
    # 檢查是否包含新増的表格標題 "各標的績效明細" (UTF-8 encoded)
    assert b"\xe5\x90\x84\xe6\xa8\x99\xe7\x9a\x84\xe7\xb8\xbe\xe6\x95\x88\xe6\x98\x8e\xe7\xb4\xb0" in response.data 

def test_backtest_single_strategy_compatibility(client):
    """
    Test 2: 單一策略相容性測試
    驗證舊版 (單一物件) 改成新版 API 後，是否仍能正常運作 (被包裝成 list)
    """
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    
    payload = {
        'symbol': '2330.TW',
        'start_date': start_date,
        'end_date': end_date,
        'short_window': 5,
        'long_window': 20,
        'initial_capital': 100000
    }
    
    response = client.post('/backtest', 
                           data=json.dumps(payload),
                           content_type='application/json')
    
    assert response.status_code == 200
    data = response.get_json()
    
    # 新版回傳結構
    assert 'portfolio_summary' in data
    assert 'individual_results' in data
    assert len(data['individual_results']) == 1
    assert data['individual_results'][0]['success'] is True

def test_portfolio_backtest(client):
    """
    Test 3: 多標的投資組合測試
    同時回測兩檔股票 (2330.TW, 0050.TW)，驗證總資產加總邏輯
    """
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    
    strategy1 = {
        'symbol': '2330.TW',
        'start_date': start_date,
        'end_date': end_date,
        'short_window': 5,
        'long_window': 20,
        'initial_capital': 100000
    }
    
    strategy2 = {
        'symbol': '0050.TW',
        'start_date': start_date,
        'end_date': end_date,
        'short_window': 10,
        'long_window': 30,
        'initial_capital': 200000
    }
    
    payload = {
        'strategies': [strategy1, strategy2]
    }
    
    response = client.post('/backtest', 
                           data=json.dumps(payload),
                           content_type='application/json')
    
    assert response.status_code == 200
    data = response.get_json()
    
    # 檢查總結
    summary = data['portfolio_summary']
    assert summary['strategy_count'] == 2
    assert summary['initial_capital'] == 300000 # 10萬 + 20萬
    
    # 檢查個別結果
    results = data['individual_results']
    assert len(results) == 2
    assert results[0]['symbol'] == '2330.TW'
    assert results[1]['symbol'] == '0050.TW'
    
    # 驗證數學邏輯: 總最終資產 = 各別最終資產相加
    total_final = results[0]['final_value'] + results[1]['final_value']
    # 允許些微浮點數誤差
    assert abs(summary['final_value'] - total_final) < 1.0

def test_partial_failure(client):
    """
    Test 4: 部分失敗測試
    一個有效代碼，一個無效代碼，驗證系統是否能部分成功
    """
    strategy1 = {
        'symbol': '2330.TW',
        'start_date': '2023-01-01',
        'end_date': '2023-12-31',
        'initial_capital': 100000
    }
    
    strategy2 = {
        'symbol': 'INVALID_999',
        'start_date': '2023-01-01',
        'end_date': '2023-12-31',
        'initial_capital': 100000
    }
    
    payload = { 'strategies': [strategy1, strategy2] }
    
    response = client.post('/backtest', 
                           data=json.dumps(payload),
                           content_type='application/json')
    
    data = response.get_json()
    results = data['individual_results']
    
    assert len(results) == 2
    assert results[0]['success'] is True
    assert results[1]['success'] is False
    assert 'error' in results[1]
    
    # 總結應該只計算成功的那個
    summary = data['portfolio_summary']
    assert summary['initial_capital'] == 100000 # 只算 2330 的本金
