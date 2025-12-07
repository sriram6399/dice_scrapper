import requests
from bs4 import BeautifulSoup
import pandas as pd
from urllib.parse import quote_plus
import time
import random
import json

def scrape_google_jobs(query, location="Remote", num_pages=1):
    """
    Scrapes Google Jobs directly using requests + bs4.
    Tries to mimic a browser to avoid CAPTCHA.
    """
    full_query = f"{query} {location}"
    print(f"Searching Google Jobs for: {full_query}")
    
    # Base URL for Google Jobs interface
    # ibp=htl;jobs triggers the job search interface
    encoded_query = quote_plus(full_query)
    url = f"https://www.google.com/search?q={encoded_query}&ibp=htl;jobs"
    
    # Rotatable headers to try and bypass simple blocking
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Referer': 'https://www.google.com/',
        'Upgrade-Insecure-Requests': '1'
    }

    jobs_data = []
    
    try:
        # Add random delay before request
        time.sleep(random.uniform(1, 3))
        
        response = requests.get(url, headers=headers, timeout=15)
        print(f"Response Status: {response.status_code}")
        
        # Save HTML for debug
        with open("google_debug.html", "w", encoding="utf-8") as f:
            f.write(response.text)
            
        if response.status_code != 200:
            print("Google refused the connection.")
            return []

        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Google Jobs selectors (Class names are obfuscated and change, but these are common recent ones)
        # We look for the main list items.
        # Try finding the job list items by specific attributes or common classes
        
        # Strategy 1: Look for job card containers
        # 'iFjolb' is a common class for the list item in the "jobs" interface
        job_cards = soup.select('li.iFjolb')
        
        # Strategy 2: If finding by class fails, look for 'div' with specific behavior or data-id
        if not job_cards:
            job_cards = soup.select('div.PwjeAc')
            
        if not job_cards:
            print("No job cards found with standard selectors. Checking for CAPTCHA or layout change.")
            # Check for CAPTCHA indicators
            if "recaptcha" in response.text.lower() or "unusual traffic" in response.text.lower():
                print("CAPTCHA DETECTED.")
            return []

        print(f"Found {len(job_cards)} potential job cards.")

        for card in job_cards:
            try:
                # Title often in a div with role='heading' or class 'bjQt8d'
                title_el = card.select_one('div[role="heading"]') or card.select_one('.vNEEBe')
                title = title_el.get_text(strip=True) if title_el else "Unknown Title"
                
                # Company
                company_el = card.select_one('.vNEEBe') # This class often reused, need to be careful
                # Sometimes company is in a separate div next to title.
                # Let's try to find the text that isn't the title.
                company = "Unknown Company"
                # Refined selector for company (often 'vNEEBe' is company, 'bjQt8d' is title)
                
                # Location
                # Often in a span or div following company
                location_el = card.select_one('.Qk80Jf') # Common class for metadata
                location = location_el.get_text(strip=True) if location_el else "Remote" # Default/Fallback
                
                # Link
                # The card usually simulates a click, but the valid link might be extracting the 'fp-t' or ID
                # Google Jobs links are complex. We might construct one or find an 'a' tag.
                # Often there is no direct href to the job board on the main list without clicking.
                # We can store the google detail link.
                job_id = card.get('data-cid') or card.get('id')
                link = f"https://www.google.com/search?q={encoded_query}&ibp=htl;jobs#fpstate=tldetail&htivrt=jobs&htidocid={job_id}"
                
                jobs_data.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "link": link,
                    "platform": "Google Jobs"
                })
                
            except Exception as e:
                pass
                
    except Exception as e:
        print(f"Google scrape error: {e}")
        
    return jobs_data

if __name__ == "__main__":
    ids = scrape_google_jobs("AI/ML Engineer", "Remote")
    print(f"Extracted {len(ids)} jobs.")
    for j in ids[:3]:
        print(j)
