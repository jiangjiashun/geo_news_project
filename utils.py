import re
from datetime import datetime


def clean_text(text: str) -> str:
    """
    清洗文本：去除首尾空格、换行符，去除多余的空白
    """
    if not text:
        return ""
    # 将多个空白字符(包括\n, \t)替换为一个空格
    return re.sub(r'\s+', ' ', text).strip()

def clean_date(date_str:str) -> str:
    try:
        datetime.strptime(date_str, '%m-%d')
        return "2025-"+date_str
    except ValueError:
        return "2025-11-xx"
    