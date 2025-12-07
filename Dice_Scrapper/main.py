from agents.scrapers.dice import DiceScraper
from agents.scrapers.linkedin import LinkedinScraper
from agents.scrapers.indeed import IndeedScraper
from agents.analyst_agent import AnalystAgent
from utils.query_parser import parse_query
import sys
import json
import io

# Force UTF-8 stdout for Windows consoles
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def main():
    print("Welcome to the Job Board Scraper Agent.")
    
    if len(sys.argv) > 1:
        user_query = " ".join(sys.argv[1:])
    else:
        user_query = input("Enter your job search query (e.g., 'python developer remote'): ")
        
    print(f"\nParsing Query: '{user_query}'")
    filters = parse_query(user_query)
    print(f"Filters Extracted: Role='{filters.role}', Location='{filters.location}', Exp='{filters.years_of_experience}', Type='{filters.job_type}'\n")
    
    # Initialize agents
    scrapers = [
        DiceScraper(),
        LinkedinScraper(),
        IndeedScraper()
    ]
    analyst = AnalystAgent()
    
    all_jobs = []
    
    # Run scrapers
    for scraper in scrapers:
        try:
            jobs = scraper.scrape(filters)
            all_jobs.extend(jobs)
        except Exception as e:
            print(f"Scraper failed: {e}")
            
    print(f"\nTotol Jobs Found: {len(all_jobs)}")
    
    # Run analysis
    if all_jobs:
        analysis = analyst.run(all_jobs)
        
        print("\n=== Market Analysis ===")
        print("Top Keywords:")
        for word, count in analysis['top_keywords']:
            print(f"  - {word}: {count}")
            
        print(f"\nSummary Themes: {analysis['summary_themes']}")
        
        # Save results
        safe_role = filters.role.replace(' ', '_').replace('/', '_').replace('\\', '_')
        filename = f"job_report_{safe_role}.json"
        with open(filename, 'w') as f:
            json.dump({
                "filters": filters.model_dump(),
                "analysis": analysis,
                "jobs": [j.model_dump() for j in all_jobs]
            }, f, indent=4)
        print(f"\nFull report saved to {filename}")
    else:
        print("No jobs found to analyze.")

if __name__ == "__main__":
    main()
