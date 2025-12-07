from models.search_filters import SearchFilters
import re
import requests
import json

def parse_query(query: str) -> SearchFilters:
    """
    Parses user query into SearchFilters using local Ollama instance (LLM).
    Falls back to regex heuristics if Ollama is unavailable.
    """
    
    # Try Ollama First
    try:
        print(f"Attempting to parse query with Ollama (model: llama3)...")
        prompt = f"""
        Extract the following fields from this job search query: "{query}".
        Fields:
        - role (string, e.g. "Python Developer")
        - location (string, e.g. "New York", "Remote")
        - years_of_experience (string, e.g. "Entry Level", "Senior", "Mid Level")
        - job_type (string, e.g. "Full-time", "Contract", "Part-time")

        Return ONLY a valid JSON object with these keys. If a field is not mentioned, use null.
        """
        
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3", 
                "prompt": prompt,
                "stream": False,
                "format": "json"
            },
            timeout=5
        )
        
        if response.status_code == 200:
            result = response.json()
            data = json.loads(result['response'])
            
            # Map LLM output to our model defaults
            return SearchFilters(
                role=data.get('role') or query,
                location=data.get('location') or "Remote", # Default to Remote if not specified/null
                years_of_experience=data.get('years_of_experience'),
                job_type=data.get('job_type')
            )
            
    except Exception as e:
        print(f"Ollama parse failed ({e}). Falling back to heuristic parsing.")

    # Fallback to Heuristics (Original Logic)
    query = query.lower()
    
    # Defaults
    location = "Remote"
    experience = None
    job_type = None
    role = query
    
    # 1. Experience Extraction
    if "fresher" in query or "entry level" in query or "junior" in query or "intern" in query:
        experience = "Entry Level"
        role = re.sub(r'\b(fresher|entry level|junior|intern)s?\b', '', role)
    elif "senior" in query or "lead" in query:
        experience = "Senior"
        role = re.sub(r'\b(senior|lead)\b', '', role)
        
    # 2. Job Type Extraction
    if "part time" in query or "part-time" in query:
        job_type = "Part-time"
        role = re.sub(r'\bpart[- ]?time\b', '', role)
    elif "contract" in query:
        job_type = "Contract"
        role = re.sub(r'\bcontract\b', '', role)
    elif "full time" in query or "full-time" in query:
        job_type = "Full-time"
        role = re.sub(r'\bfull[- ]?time\b', '', role)

    # 3. Location Extraction (Simple heuristic for "remote")
    if "remote" in query:
        location = "Remote"
        role = re.sub(r'\bremote\b', '', role)
    elif "hybrid" in query:
        location = "Hybrid"
        role = re.sub(r'\bhybrid\b', '', role)
    
    # Clean up role string
    role = re.sub(r'\b(roles?|jobs?|openings?|positions?|for|in|at)\b', '', role)
    role = " ".join(role.split()) # Remove extra spaces
    
    return SearchFilters(
        role=role,
        location=location,
        years_of_experience=experience,
        job_type=job_type
    )
