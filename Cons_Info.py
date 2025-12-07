import wikipediaapi
import wikipedia
import pandas as pd
import time
import random
import torch
import os
from transformers import pipeline

# ✅ Debug Mode Toggle
DEBUG = True  # Set to False to disable debug logging

# ✅ Wikipedia API Setup
USER_AGENT = "YourScriptName/1.0 (Contact: your-email@example.com)"
wiki_wiki = wikipediaapi.Wikipedia(user_agent=USER_AGENT, language='en')

# ✅ Load LLaMA Model on GPU with Half Precision (`bfloat16`)
MODEL_NAME = "meta-llama/Llama-3.2-3B-Instruct"
device = "cuda" if torch.cuda.is_available() else "cpu"

try:
    print("🔄 Loading LLaMA model...")
    pipe = pipeline(
        "text-generation",
        model=MODEL_NAME,
        torch_dtype=torch.bfloat16,
        device_map="auto",
    )
    print("✅ LLaMA model loaded successfully.")
except Exception as e:
    print(f"❌ Error loading LLaMA model: {e}")
    exit(1)

# ✅ Telugu-speaking states
telugu_states = ["Andhra Pradesh", "Telangana"]

# ✅ Output file path
output_file = "Indian_Owned_Companies.xlsx"

# ✅ Function to search Wikipedia for a company
def search_wikipedia(company):
    """Search Wikipedia for a page related to the company."""
    try:
        print(f"🔍 Searching Wikipedia for {company}...")
        search_results = wikipedia.search(company, results=5)  
        if not search_results:
            print(f"❌ No Wikipedia results found for {company}")
            return None
        print(f"✅ Wikipedia match found: {search_results[0]}")
        return search_results[0]  
    except Exception as e:
        print(f"❌ Wikipedia search error for {company}: {e}")
        return None

# ✅ Function to query LLaMA model directly
def query_llama(prompt):
    """Generates a response using LLaMA with role-based prompting."""
    try:
        messages = [
            {"role": "system", "content": "You are an AI assistant that extracts information from text. Your task is to find the owner's name and nationality from company descriptions."},
            {"role": "user", "content": prompt},
        ]

        output = pipe(
            messages,
            max_new_tokens=100,  # Prevents infinite generation
        )
        response = output[0]["generated_text"]
        return response
    except Exception as e:
        print(f"❌ LLaMA inference error: {e}")
        return ""

# ✅ Function to retrieve owner info using Wikipedia & LLaMA
def get_owner_from_wikipedia(company):
    """Fetch company ownership details using Wikipedia and LLaMA."""
    try:
        closest_match = search_wikipedia(company)
        if not closest_match:
            return None, None

        # Load Wikipedia page
        page = wiki_wiki.page(closest_match)
        if not page.exists():
            print(f"❌ Wikipedia page not found for {closest_match}")
            return None, None

        print(f"✅ Wikipedia page found: {closest_match}")

        # ✅ Extract Full Page Text (First 2000 characters for processing)
        page_text = page.text[:2000]  

        owner_prompt = f"""
Extract the name and nationality of the owner or founder of {company} from the text below.
- Output format: Owner Name (Country)
- Example: Mukesh Ambani (India)

Company: {company}
Text:
{page_text}
"""

        response = query_llama(owner_prompt)

        # ✅ Debug LLaMA Response
        if DEBUG:
            print(f"🔍 LLaMA raw output for {company}: {response}")

        # ✅ Validate LLaMA Output
        if response.strip() == owner_prompt.strip():
            print(f"⚠️ LLaMA echoed the question. Retrying...")
            return None, None  

        if "(" in response and ")" in response:
            owner_name = response.split("(")[0].strip()
            nationality = response.split("(")[1].strip(")")
            is_indian = "India" in nationality or "Indian" in nationality
        else:
            owner_name = response.strip()
            is_indian = "India" in response or "Indian" in response

        return owner_name, is_indian

    except Exception as e:
        print(f"❌ LLaMA inference error for {company}: {e}")
        return None, None  

# ✅ Load Excel Data
file_path = "EmployerInformation.xlsx"
try:
    df = pd.read_excel(file_path, engine="openpyxl")
    print("✅ Excel file loaded successfully.")
except Exception as e:
    print(f"❌ Error loading Excel file: {e}")
    exit(1)  

# ✅ Process Companies
threshold = 10  
df["Total Petitions"] = df.iloc[:, -4:].sum(axis=1)
company_petition_counts = df.groupby("Employer")["Total Petitions"].sum()
selected_companies = company_petition_counts[company_petition_counts > threshold].index.tolist()

# ✅ Process Each Company
for index, company in enumerate(selected_companies):
    print(f"\n🔍 Processing: {company}")

    owner_name, is_indian = get_owner_from_wikipedia(company)  

    if not owner_name:
        print(f"⚠️ Skipping {company} - Owner not found")
        continue  

    print(f"✅ Owner Found: {owner_name} | Indian: {is_indian}")

    # ✅ Save the data after each iteration
    new_entry = pd.DataFrame([{
        "Company": company,
        "Owner": owner_name,
        "Indian Owner": "Yes" if is_indian else "No"
    }])

    if os.path.exists(output_file):
        with pd.ExcelWriter(output_file, mode="a", if_sheet_exists="overlay", engine="openpyxl") as writer:
            new_entry.to_excel(writer, index=False, header=False)
    else:
        new_entry.to_excel(output_file, index=False, engine="openpyxl")

    time.sleep(random.uniform(2, 4))  

print(f"\n✅ Process complete. Results saved to {output_file}.")
