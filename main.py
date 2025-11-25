from fastapi import FastAPI, Depends,Query
import models
import crud 
import schemas
import crawler   # 导入你的模型文件
from database import engine,SessionLocal # 导入引擎
from sqlalchemy.orm import Session
from typing import List
import asyncio
import time
from contextlib import asynccontextmanager

# main.py 顶部

NEWS_CACHE = {}
CACHE_EXPIRATION_SECONDS = 60 # 缓存 1 分钟

# 定义清洁工任务
async def clear_expired_cache_task():
    while True:
        # 1. 每隔 60 秒醒来一次
        await asyncio.sleep(60) 
        
        # 2. 开始打扫
        current_time = time.time()
        # 注意：在遍历字典时删除元素会报错，所以要先转换成 list
        keys_to_delete = []
        
        for key, value in NEWS_CACHE.items():
            if current_time - value["timestamp"] > CACHE_EXPIRATION_SECONDS:
                keys_to_delete.append(key)
        
        for key in keys_to_delete:
            del NEWS_CACHE[key]
            
        if keys_to_delete:
            print(f"🧹 [Cleaner] 自动清理了 {len(keys_to_delete)} 条过期缓存")

# 生命周期管理器：在 App 启动和关闭时做事
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 启动时 ---
    print("🚀 启动后台清理任务...")
    # 创建一个后台任务跑清洁工，不阻塞主线程
    task = asyncio.create_task(clear_expired_cache_task())
    
    yield # 这里的 yield 分隔了启动和关闭
    
    # --- 关闭时 ---
    print("🛑 关闭后台清理任务...")
    task.cancel() # 取消任务

# 关键：把 lifespan 挂载到 App 上
app = FastAPI(title="地质新闻聚合平台", lifespan=lifespan)

models.Base.metadata.create_all(bind=engine)

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/scrape/")
async def create_item(db: Session = Depends(get_db)):
    news_cug_data_list = await crawler.fetch_cug_news()

    if not news_cug_data_list:
        print("CUG 未抓取到任何数据或爬虫出错")
    
    news_cea_data_list = await crawler.fetch_cea_news()

    if not news_cea_data_list:
        print("CEA 未抓取到任何数据或爬虫出错")
    
    news_data_list = []

    news_data_list.extend(news_cug_data_list)
    news_data_list.extend(news_cea_data_list)

    if not news_data_list:
        return {"message": "未抓取到任何数据或爬虫出错"}
    
    added_count = 0

    for news_item in news_data_list:
        if crud.get_news_by_link(db,link=news_item["link"]):
            continue

        news_schema = schemas.NewsCreate(**news_item)

        crud.create_news(db, news=news_schema)
        added_count += 1

    return {
        "status": "success",
        "total_found": len(news_data_list),
        "new_added": added_count,
        "message": f"爬取完成，共发现 {len(news_data_list)} 条，新增入库 {added_count} 条。"
    }


# 接口 B: 查看新闻 (展示功能)
@app.get("/news/", response_model=List[schemas.News])
def read_news(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    # 直接调用 CRUD 读取数据
    news_list = crud.get_all_news(db, skip=skip, limit=limit)
    return news_list

# 接口 B: 查看新闻 查询数据库关键字
@app.get("/news/dbkey/")
def read_news_dbkey(keyword: str =  Query(None, description="搜索关键词，例如：地震"),skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    # 2. 调用新的 CRUD 函数 (在数据库层面过滤)
    # 这样搜出来的一定是符合要求的，而且不会受分页截断的影响
    news_list = crud.search_news_by_keyword(db, keyword=keyword, skip=skip, limit=limit)
    
    # 3. 返回字典结构 (现在不会报错了，因为我们去掉了 response_model 的限制)
    return {
        "keyword": keyword,
        "total_count": len(news_list),
        "data": news_list
    }

@app.delete("/news/all/")
def delete_all(db: Session = Depends(get_db)):

    deleted_count = crud.delete_all_news(db)

    return{
        "message": f"成功删除数据库中所有 {deleted_count} 条新闻记录。",
        "deleted_count": deleted_count
    }

#根据关键字查询,不经过数据库
@app.get("/news/crakey/")
async def search_news(keyword: str =  Query(None, description="搜索关键词，例如：地震")):
    if not keyword:
        return {"message": "请输入关键词进行搜索"}

    if keyword in NEWS_CACHE:
        cache_data = NEWS_CACHE[keyword]
        if time.time() - cache_data["timestamp"] <CACHE_EXPIRATION_SECONDS:
            print(f"⚡️ [CACHE] 命中缓存，关键词: {keyword}")
            return cache_data["data"]
    print(f"🚀 收到搜索请求，关键词: {keyword}. 缓存未命中，开始爬取...")

    # --- 并发执行 (AsyncIO 的高光时刻) ---
    # 同时启动两个爬虫任务
    task1 = crawler.fetch_cug_news(keyword)
    task2 = crawler.fetch_cea_news(keyword) # 如果你写了第二个爬虫的话
    
    # 等待所有结果回来
    results = await asyncio.gather(task1, task2)

    # results 是一个列表的列表 [[cug_news...], [cea_news...]]
    # 我们把它合并成一个大列表
    all_news = []
    for source_news in results:
        all_news.extend(source_news)

    final_result = {
        "keyword": keyword,
        "total_count": len(all_news),
        "data": all_news
    }

    NEWS_CACHE[keyword] = {"timestamp": time.time(), "data": final_result}

    return final_result