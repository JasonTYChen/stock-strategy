import sys
import os

# 將專案根目錄加入 Python Path，這樣才能 import app.py
# __file__ 是這個檔案 (api.py) 的路徑
# os.path.dirname(__file__) 是 netlify/functions/
# ../.. 就會回到專案根目錄
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from app import app as flask_app
import aws_wsgi

def handler(event, context):
    # 使用 aws-wsgi 將 Lambda 事件轉換為 Flask 請求
    return aws_wsgi.response(flask_app, event, context)
