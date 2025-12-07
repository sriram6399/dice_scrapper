from pydantic import BaseModel
from typing import Optional
from datetime import date

class JobPosting(BaseModel):
    title: str
    company: str
    location: str
    date_posted: Optional[str] = None
    source: str
    url: str
    description: Optional[str] = "No description available"
