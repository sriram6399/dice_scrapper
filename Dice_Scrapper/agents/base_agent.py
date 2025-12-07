from abc import ABC, abstractmethod
from typing import List
from models.search_filters import SearchFilters
from models.job_posting import JobPosting

class BaseAgent(ABC):
    @abstractmethod
    def run(self):
        pass

class ScraperAgent(BaseAgent):
    def run(self):
        # Default run behavior could be to scrape with empty filters or raise error
        # But better to just satisfy the ABC. 
        pass

    @abstractmethod
    def scrape(self, filters: SearchFilters) -> List[JobPosting]:
        pass
