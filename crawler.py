import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from utils import clean_text
from utils import clean_date
import asyncio
from typing import Callable, Any
import time

MAX_ATTEMPTS = 3 # 最大重试次数

def retry(func: Callable) -> Callable:
    def wrapper(*args, **kwargs) -> Any:
        attempts = 0
        while attempts < MAX_ATTEMPTS:
            try:
                # 核心：执行原函数，并 await 结果
                result = func(*args, **kwargs)
                return result # 成功时返回结果并退出
            except Exception as e:
                attempts += 1
                if attempts < MAX_ATTEMPTS:
                    # 如果不是最后一次尝试，等待并继续循环
                    time.sleep(1) 
                else:
                    print(f"❌ [Retry] 达到最大重试次数 ({MAX_ATTEMPTS})，最终失败！")
                    raise e # 抛出原始异常
    return wrapper

# 注意：如果你的爬虫函数是 async 的，你需要稍微修改上面的 retry 逻辑，让它支持 await
# 让我们使用支持 async 的版本，它需要用 asyncio.sleep:

def async_retry(func: Callable) -> Callable:
    async def wrapper(*args, **kwargs) -> Any:
        attempts = 0
        while attempts < MAX_ATTEMPTS:
            try:
                result = await func(*args, **kwargs) # ⚡️ 必须加 await
                return result 
            except Exception as e:
                attempts += 1
                if attempts < MAX_ATTEMPTS:
                    print(f"⚠️ [Retry] 任务失败，第 {attempts} 次重试...")
                    await asyncio.sleep(1) # ⚡️ 必须用 asyncio.sleep
                else:
                    print(f"❌ [Retry] 任务最终失败！")
                    raise e
        return None
    return wrapper


# 模板：通用的抓取+解析函数
@async_retry
async def fetch_cug_news(keyword: str = ""):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"} # 伪装成浏览器
    # 4. 循环提取：像剥洋葱一样处理每一条新闻
    url = "https://www.cug.edu.cn/" # 用于拼接完整链接
    
    print(f"🔍 [CUG] 正在搜索关键词: '{keyword}' ...")

    news_data = []

    print(f"🕷️ [Crawler] 开始抓取: {url}")

    async with httpx.AsyncClient(headers=headers) as client:
        try:
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                print(f"[Crawler] 请求失败:{resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, "html.parser")

            # 使用我们昨天验证过的选择器：抓取主新闻区
            # 注意：根据昨天的经验，我们要确保抓取的是新闻列表
            # 这里使用一个比较通用的查找方式：找 href 里包含 info 的链接
            links = soup.select("a[href*='info']")

            seen_links = set()

            for link_tag in links:
                title = link_tag.get_text(strip=True)
                href = link_tag.get("href")

                date_tag = link_tag.select_one("span")
                if date_tag:
                    date_str = date_tag.get_text(strip=True)
                    date = clean_date(date_str)
                else:
                    date = "2025-11-xx"
            
                if not title or len(title) < 4:
                    continue
                if keyword not in title:
                    continue

                full_link = urljoin(url,href)

                if full_link in seen_links:
                    continue
                seen_links.add(full_link)

                news_item = {
                    "title": title,
                    "date": date,
                    "link": full_link,
                    "source": "中国地质大学"
                }
                news_data.append(news_item)
            
            print(f"[Crawler CUG] 抓取完成，共找到{len(news_data)}条新闻")
            return news_data
        except Exception as e:
            print(f"❌ [Crawler] 发生错误: {e}")
            return []
        
# 模板：通用的抓取+解析函数,地震局
@async_retry
async def fetch_cea_news(keyword: str = ""):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"} # 伪装成浏览器
    # 4. 循环提取：像剥洋葱一样处理每一条新闻
    url = "https://www.cea.gov.cn/" # 用于拼接完整链接
    
    print(f"🔍 [CEA] 正在搜索关键词: '{keyword}' ...")

    news_data = []

    print(f"🕷️ [Crawler] 开始抓取: {url}")

    async with httpx.AsyncClient(headers=headers) as client:
        try:
            resp = await client.get(url, timeout=10.0)
            if resp.status_code != 200:
                print(f"[Crawler] 请求失败:{resp.status_code}")
                return []
            
            soup = BeautifulSoup(resp.text, "html.parser")

            # 使用我们昨天验证过的选择器：抓取主新闻区
            # 注意：根据昨天的经验，我们要确保抓取的是新闻列表
            # 这里使用一个比较通用的查找方式：找 href 里包含 info 的链接
            links = soup.select("a[href*='xwzx']")

            seen_links = set()

            for link_tag in links:
                title = link_tag.get_text(strip=True)
                href = link_tag.get("href")

                date_tag = link_tag.select_one("span")
                if date_tag:
                    date_str = date_tag.get_text(strip=True)
                    date = clean_date(date_str)
                else:
                    date = "2025-11-xx"
            
                if not title or len(title) < 4:
                    continue
                if keyword not in title:
                    continue

                full_link = urljoin(url,href)

                if full_link in seen_links:
                    continue
                seen_links.add(full_link)

                news_item = {
                    "title": title,
                    "date": date,
                    "link": full_link,
                    "source": "中国地震局"
                }
                news_data.append(news_item)
            
            print(f"[Crawler CEA] 抓取完成，共找到{len(news_data)}条新闻")
            return news_data
        except Exception as e:
            print(f"❌ [Crawler] 发生错误: {e}")
            return []