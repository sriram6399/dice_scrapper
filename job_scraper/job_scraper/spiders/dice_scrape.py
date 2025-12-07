import scrapy
import traceback
import os
import re
import pandas as pd
import time
from scrapy.crawler import CrawlerProcess
from bs4 import BeautifulSoup
from keybert import KeyBERT
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

# Initialize KeyBERT model
kw_model = KeyBERT()

# Dice job search URL (Filter for CONTRACT positions)
DICE_URL_TEMPLATE = "https://www.dice.com/jobs?q=.NET+Developer+{}&location=USA&filters.employmentType=CONTRACTS"

# Experience levels to scrape
EXPERIENCE_LEVELS = ["junior", "mid", "senior"]

# ✅ Ensures at least 1000 jobs are scraped
MIN_JOBS = 1500


class DotNetSpider(scrapy.Spider):
    name = "dotnet_spider"

    def __init__(self):
        """Initialize Selenium WebDriver"""
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in headless mode
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

    def start_requests(self):
        """Generate requests for different experience levels."""
        try:
            for level in EXPERIENCE_LEVELS:
                url = DICE_URL_TEMPLATE.format(level)
                yield scrapy.Request(url, self.parse, meta={"experience": level})
        except Exception as e:
            print(f"⚠ ERROR in start_requests(): {str(e)}")
            traceback.print_exc()

    def parse(self, response):
        """Use Selenium to load multiple pages and extract job IDs."""
        try:
            experience = response.meta["experience"]
            self.driver.get(response.url)
            self.driver.implicitly_wait(5)  # Wait for JavaScript to load

            job_links = []  # Store all job links
            page_number = 1  # Track current page

            while len(job_links) < MIN_JOBS:  # Stop at 1000 jobs
                print(f"📄 Scraping Page {page_number} for {experience} jobs...")

                # Extract job IDs from job listings
                job_elements = self.driver.find_elements(By.CSS_SELECTOR, "a[data-cy='card-title-link']")
                job_ids = [job.get_attribute("id") for job in job_elements if job.get_attribute("id")]

                # Construct job URLs
                new_links = [f"https://www.dice.com/job-detail/{job_id}" for job_id in job_ids]
                job_links.extend(new_links)

                # Print for debugging
                for job_url in new_links:
                    print(f"🔗 Found Job: {job_url}")
                    yield scrapy.Request(job_url, self.parse_job, meta={"experience": experience})

                # Find all available page links
                try:
                    pagination_links = self.driver.find_elements(By.CSS_SELECTOR, "li.pagination-page a.page-link")
                    page_numbers = [link.text.strip() for link in pagination_links if link.text.strip().isdigit()]

                    # Find the next page number
                    if str(page_number + 1) in page_numbers:
                        next_page_button = self.driver.find_element(By.XPATH, f"//a[@class='page-link' and text()='{page_number + 1}']")
                        next_page_button.click()
                        time.sleep(10)  # ✅ Increased sleep time for page loading
                        self.driver.implicitly_wait(5)  # Wait for jobs to load
                        page_number += 1
                    else:
                        print("⚠ No more pages available!")
                        break  # Stop if there are no more pages

                except Exception as e:
                    print(f"⚠ Pagination Error: {e}")
                    break  # Stop if there are no more pages

        except Exception as e:
            print(f"Error in parse(): {str(e)}")
            traceback.print_exc()

    def parse_job(self, response):
        """Extract full job descriptions from individual job pages."""
        try:
            experience = response.meta["experience"]
            job_url = response.url
            soup = BeautifulSoup(response.text, "html.parser")

            job_description = soup.get_text(separator=" ").strip()

            if not job_description:
                print(f"⚠ No job description found for {job_url}")
                return

            # ✅ Save job data to CSV
            df = pd.DataFrame([{"experience": experience, "url": job_url, "description": job_description}])
            df.to_csv("jobs.csv", mode="a", header=not os.path.exists("jobs.csv"), index=False)

            print(f"✅ Scraped job description for {experience}: {job_url}")

        except Exception as e:
            print(f"⚠ ERROR in parse_job(): {str(e)}")
            traceback.print_exc()

    def closed(self, reason):
        """Close Selenium driver when Scrapy finishes."""
        self.driver.quit()
        print("✅ Selenium WebDriver closed.")


# ✅ Step 1: Run Scrapy and Scrape Job Listings
if __name__ == "__main__":
    try:
        process = CrawlerProcess()
        process.crawl(DotNetSpider)
        process.start()
    except Exception as e:
        print(f"⚠ ERROR while running Scrapy: {str(e)}")
        traceback.print_exc()

    # ✅ Step 2: Load Scraped Data
    try:
        if not os.path.exists("jobs.csv"):
            print("❌ No jobs found! Exiting...")
            exit()

        df = pd.read_csv("jobs.csv")
        print(f"✅ Loaded {len(df)} job descriptions from CSV.")

    except Exception as e:
        print(f"⚠ ERROR while loading jobs.csv: {str(e)}")
        traceback.print_exc()
        exit()

    # ✅ Step 3: Preprocess Job Descriptions
    def clean_job_description(text):
        """Removes unwanted text like social media links, job site disclaimers."""
        try:
            text = str(text)  # Convert NaN to empty string if needed
            text = re.sub(r"http\S+|www\S+|https\S+", "", text, flags=re.MULTILINE)
            text = re.sub(r"Employers have access to.*?Report this job Dice Id:.*?", "", text, flags=re.DOTALL)
            text = re.sub(r"\s+", " ", text).strip()
            return text
        except Exception as e:
            print(f"⚠ ERROR while cleaning job description: {str(e)}")
            traceback.print_exc()
            return ""

    try:
        df["description"] = df["description"].apply(clean_job_description)
        print("✅ Successfully cleaned job descriptions!")
    except Exception as e:
        print(f"⚠ ERROR during job description cleaning: {str(e)}")
        traceback.print_exc()
        exit()

    # ✅ Step 4: Extract Keywords Using KeyBERT
    try:
        for level in EXPERIENCE_LEVELS:
            descriptions = df[df["experience"] == level]["description"].tolist()
            if not descriptions:
                print(f"⚠ No job descriptions found for {level}. Skipping keyword extraction.")
                continue

            print(f"🔹 Extracting keywords for {level}...")

            combined_text = " ".join(descriptions[:1000])  # Limit data to avoid memory issues
            keywords = kw_model.extract_keywords(combined_text, keyphrase_ngram_range=(1, 2), stop_words="english", top_n=150)

            # Save keywords to a text file
            filename = f"keywords_{level}.txt"
            with open(filename, "w", encoding="utf-8") as f:
                f.write(f"Top Extracted Keywords for {level} .NET Developer Jobs:\n")
                for kw, score in keywords:
                    f.write(f"{kw}: {score:.4f}\n")

            print(f"✅ Keywords saved in {filename}")

    except Exception as e:
        print(f"⚠ ERROR during keyword extraction: {str(e)}")
        traceback.print_exc()

print("✅ Keyword extraction complete! Check the generated text files.")
