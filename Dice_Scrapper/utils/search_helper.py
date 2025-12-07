import requests
from bs4 import BeautifulSoup
from typing import List, Dict
import time
import random

def search_yahoo(query: str, num_results: int) -> List[Dict]:
    print(f"DEBUG: Searching Yahoo: {query}")
    results = []
    url = "https://search.yahoo.com/search"
    params = {'p': query, 'n': num_results}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    }
    
    try:
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        if resp.status_code != 200:
            print(f"Yahoo returned status {resp.status_code}")
            return []
            
        soup = BeautifulSoup(resp.text, 'html.parser')
        algo_items = soup.select('div.algo')
        
        for item in algo_items:
            try:
                title_el = item.select_one('h3.title a')
                if not title_el:
                    continue
                results.append({
                    "title": title_el.get_text(strip=True),
                    "link": title_el['href'],
                    "snippet": (item.select_one('.compText') or item.select_one('p')).get_text(strip=True) if (item.select_one('.compText') or item.select_one('p')) else ""
                })
            except:
                continue
    except Exception as e:
        print(f"Yahoo search error: {e}")
        
    return results

def search_ddg_lite(query: str) -> List[Dict]:
    print(f"DEBUG: Searching DDG Lite: {query}")
    results = []
    url = "https://lite.duckduckgo.com/lite/"
    payload = {'q': query}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Referer": "https://lite.duckduckgo.com/"
    }
    
    try:
        # DDG often blocks lite without proper handling, but let's try
        # Sometimes GET works better for lite? No Post is standard.
        resp = requests.post(url, data=payload, headers=headers, timeout=10)
        if resp.status_code != 200:
            print(f"DDG Lite returned status {resp.status_code}")
            return []
            
        soup = BeautifulSoup(resp.text, 'html.parser')
        links = soup.select('a.result-link')
        for link in links:
            try:
                title = link.get_text(strip=True)
                href = link['href']
                snippet = "Snippet extraction simplified for Lite"
                results.append({
                    "title": title,
                    "link": href,
                    "snippet": snippet
                })
            except:
                continue
    except Exception as e:
        print(f"DDG Lite search error: {e}")
        
    return results

def search_web(query: str, num_results: int = 10) -> List[Dict]:
    """
    Tries Yahoo first, then DDG Lite.
    """
    results = search_yahoo(query, num_results)
    if results:
        return results
        
    print("Yahoo returned 0 results. Falling back to DuckDuckGo Lite...")
    time.sleep(1) 
    
    results = search_ddg_lite(query)
    return results
