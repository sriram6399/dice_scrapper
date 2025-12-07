from pydantic import BaseModel
from typing import Optional

class SearchFilters(BaseModel):
    role: str
    location: Optional[str] = "Remote"
    years_of_experience: Optional[str] = None # e.g. "Entry Level", "Senior"
    job_type: Optional[str] = None # e.g. "Full-time", "Contract"
