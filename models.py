from sqlalchemy import Column,Integer,String
from database import Base

class DBNews(Base):

    __tablename__="news"

    id=Column(Integer,primary_key=True,index=True)

    title=Column(String,index=True)#标题

    date=Column(String)#日期

    link=Column(String,unique=True)#链接，防止重复爬取

    source = Column(String)#来源，如'CUG'