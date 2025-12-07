from agents.base_agent import ScraperAgent
from models.search_filters import SearchFilters
from models.job_posting import JobPosting
from typing import List
from utils.search_helper import search_web

class DiceScraper(ScraperAgent):
    def scrape(self, filters: SearchFilters) -> List[JobPosting]:
        print(f"Starting Dice extraction for {filters.role}...")
        jobs = []
        
        queries = []
        # 1. Strict
        q = f'site:dice.com "{filters.role}"'
        if filters.location and filters.location.lower() != "remote":
             q += f' "{filters.location}"'
        elif filters.location and filters.location.lower() == "remote":
             q += ' "Remote"'
        queries.append(q)
        
        # 2. Medium (Role + Location)
        if filters.location:
            q = f'site:dice.com {filters.role} {filters.location}'
            queries.append(q)
            
        # 3. Broad (Role only)
        q = f'site:dice.com {filters.role}'
        queries.append(q)
        
        for query in queries:
            print(f"Trying query: {query}")
            results = search_web(query, num_results=20)
            if results:
                print(f"Found {len(results)} results.")
                for res in results:
                    jobs.append(JobPosting(
                        title=res['title'],
                        company="Unknown", location=filters.location or "See Description",
                        source="Dice", url=res['link'], description=res['snippet']
                    ))
                break 
            else:
                print("0 results. Relaxing query...")
                
        return jobs
