from sqlalchemy.orm import Session
import models
import schemas
from sqlalchemy import text

def get_news_by_link(db: Session, link: str):
    return db.query(models.DBNews).filter(models.DBNews.link == link).first()

def create_news(db: Session, news: schemas.NewsBase):
    db_news = models.DBNews(**news.dict())
    db.add(db_news)
    db.commit()
    db.refresh(db_news)
    return db_news

def get_all_news(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.DBNews).offset(skip).limit(limit).all()

# 5. 删除所有新闻 (Delete All) - 修复版
def delete_all_news(db: Session):
    # 1. 记录删除前的数量 (可选，用于返回信息)
    initial_count = db.query(models.DBNews).count()
    
    # 2. 执行批量删除操作
    # 使用 execute 来执行一个删除所有记录的 SQL 语句
    db.execute(text("DELETE FROM news"))
    
    # 3. 提交更改，让数据库确认删除
    db.commit()
    
    # 4. 刷新会话，确保后续查询结果是新的
    db.expunge_all() # 清除 Session 中的所有对象，强制下次查询从数据库获取最新数据
    
    # 5. 返回被删除的数量 (这里直接用初始数量，或返回一个成功的状态)
    return initial_count


# 新增：根据关键词搜索 (真正的数据库过滤)
def search_news_by_keyword(db: Session, keyword: str, skip: int = 0, limit: int = 100):
    # 1. 构建基础查询
    query = db.query(models.DBNews)
    
    # 2. 如果有关键词，添加过滤条件 (WHERE title LIKE %keyword%)
    if keyword:
        query = query.filter(models.DBNews.title.contains(keyword))
        
    # 3. 应用分页并执行
    return query.offset(skip).limit(limit).all()