from agents.base_agent import ScraperAgent
from models.search_filters import SearchFilters
from models.job_posting import JobPosting
from typing import List
from utils.search_helper import search_web

class LinkedinScraper(ScraperAgent):
    def scrape(self, filters: SearchFilters) -> List[JobPosting]:
        print(f"Starting LinkedIn extraction for {filters.role}...")
        jobs = []
        
        queries = []
        # Strict
        q = f'site:linkedin.com/jobs "{filters.role}"'
        if filters.location: q += f' "{filters.location}"'
        queries.append(q)
        
        # Broad
        q = f'site:linkedin.com/jobs {filters.role}'
        queries.append(q)
        
        for query in queries:
            print(f"Trying query: {query}")
            results = search_web(query, num_results=20)
            if results:
                print(f"Found {len(results)} results.")
                for res in results:
                    jobs.append(JobPosting(
                        title=res['title'],
                        company="Unknown", location="See Description", source="LinkedIn",
                        url=res['link'], description=res['snippet']
                    ))
                break
            else:
                print("0 results. Relaxing query...")
                
        return jobs
