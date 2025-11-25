from pydantic import BaseModel
from typing import Optional

class NewsBase(BaseModel):
    title: str
    date: str
    link: str
    source: str

class NewsCreate(NewsBase):
    pass

class News(NewsBase):
    id:int

    class Config:
        from_attributes=True