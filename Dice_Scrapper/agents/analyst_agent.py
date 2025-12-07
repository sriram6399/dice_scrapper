from agents.base_agent import BaseAgent
from models.job_posting import JobPosting
from typing import List, Dict
import collections
import re

class AnalystAgent(BaseAgent):
    def run(self, jobs: List[JobPosting]):
        print(f"Analyzing {len(jobs)} job postings...")
        
        keywords = self.extract_keywords(jobs)
        summary = self.summarize_requirements(jobs)
        
        return {
            "top_keywords": keywords,
            "summary_themes": summary
        }

    def extract_keywords(self, jobs: List[JobPosting]) -> List[tuple]:
        # Basic frequency analysis for MVP
        text = " ".join([job.title + " " + (job.description or "") for job in jobs]).lower()
        
        # Define common technical keywords
        tech_stack = {
            "python", "java", "javascript", "typescript", "react", "angular", "vue",
            "aws", "azure", "gcp", "docker", "kubernetes", "sql", "nosql", "mongodb",
            "postgresql", "machine learning", "ai", "data science", "git", "ci/cd",
            "rest api", "graphql", "linux", "agile", "scrum"
        }
        
        found_keywords = []
        for word in text.split():
            # Remove punctuation
            clean_word = re.sub(r'[^\w\s]', '', word)
            if clean_word in tech_stack:
                found_keywords.append(clean_word)
        
        # Also check for multi-word phrases
        for phrase in ["machine learning", "data science", "rest api", "ci/cd"]:
            if phrase in text:
                count = text.count(phrase)
                for _ in range(count):
                    found_keywords.append(phrase)
                    
        return collections.Counter(found_keywords).most_common(10)

    def summarize_requirements(self, jobs: List[JobPosting]) -> str:
        # Without LLM, returning a heuristic summary
        if not jobs:
            return "No jobs to analyze."
            
        return f"across {len(jobs)} listings. Common titles include: {', '.join(set([j.title for j in jobs[:5]]))}"
