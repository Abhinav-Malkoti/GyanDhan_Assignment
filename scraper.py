import requests
from bs4 import BeautifulSoup
import json
import time
import re


# ---- settings ----

BASE_URL = "https://www.coventry.ac.uk"

MAX_COURSES = 5
DELAY_BETWEEN_REQUESTS = 2

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-GB,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

COURSE_LISTING_URLS = [
    f"{BASE_URL}/study-at-coventry/postgraduate-study/az-course-list/",
    f"{BASE_URL}/study-at-coventry/undergraduate-study/course-finder/",
]


# ---- helper functions ----

def get_dynamic_course_urls():
    """
    Fetch the course listing page and extract up to MAX_COURSES links dynamically.
    """
    for listing_url in COURSE_LISTING_URLS:
        print(f"Checking for course links at: {listing_url}")
        soup = get_page(listing_url)
        if not soup:
            continue
            
        links = []
        for a in soup.find_all('a'):
            href = a.get('href', '')
            if '/course-structure/' in href:
                # Resolve relative URLs
                if href.startswith('/'):
                    full_url = f"{BASE_URL}{href}"
                else:
                    full_url = href
                    
                # Remove query params like ?term=2026-27 so we get the clean URL
                clean_url = full_url.split('?')[0]
                
                # Make sure the url is unique and ends with a slash (most coventry urls do)
                if not clean_url.endswith('/'):
                    clean_url += '/'
                
                if clean_url not in links:
                    links.append(clean_url)
                    if len(links) >= MAX_COURSES:
                        return links
                        
        if links:
            return links
            
    print("Could not find dynamic course links!")
    return []

def get_page(url):
    """
    Download and parse a page. Returns a BeautifulSoup object.
    Returns None if something goes wrong so the rest of the script doesn't crash.
    """
    try:
        print(f"  Fetching: {url}")
        r = requests.get(url, headers=HEADERS, timeout=30)
        r.raise_for_status()
        return BeautifulSoup(r.text, "lxml")
    except Exception as e:
        print(f"  ERROR fetching {url}: {e}")
        return None


def get_text(tag):
    """
    Get clean text from a BS4 tag. Returns "NA" if tag is None or empty.
    """
    if tag is None:
        return "NA"
    t = tag.get_text(separator=" ", strip=True)
    return t if t else "NA"


def search_text(soup, keywords):
    """
    Look through all paragraphs, list items etc. on the page for any
    tag whose text contains one of the given keywords.
    Returns the raw text of the first match, or "NA".
    
    Raw text is fine per the assignment spec so I'm not cleaning anything.
    """
    for tag in soup.find_all(["p", "li", "div", "span", "dd", "td"]):
        text = tag.get_text(" ", strip=True)
        for kw in keywords:
            if kw.lower() in text.lower():
                # ignore very short matches or huge blocks (probably nav/footer)
                if 8 < len(text) < 900:
                    return text
    return "NA"


# ---- main scraping function ----

def scrape_course(url):
    """
    Visit one course page and extract all required fields.
    Any field that can't be found is set to "NA".
    """

    # start with all fields set to NA
    data = {
        "program_course_name":                  "NA",
        "university_name":                      "Coventry University",
        "course_website_url":                   url,
        "campus":                               "NA",
        "country":                              "United Kingdom",
        "address":                              "NA",
        "study_level":                          "NA",
        "course_duration":                      "NA",
        "all_intakes_available":                "NA",
        "mandatory_documents_required":         "NA",
        "yearly_tuition_fee":                   "NA",
        "scholarship_availability":             "NA",
        "gre_gmat_mandatory_min_score":         "NA",
        "indian_regional_institution_restrictions": "NA",
        "class_12_boards_accepted":             "NA",
        "gap_year_max_accepted":                "NA",
        "min_duolingo":                         "NA",
        "english_waiver_class12":               "NA",
        "english_waiver_moi":                   "NA",
        "min_ielts":                            "NA",
        "kaplan_test_of_english":               "NA",
        "min_pte":                              "NA",
        "min_toefl":                            "NA",
        "ug_academic_min_gpa":                  "NA",
        "twelfth_pass_min_cgpa":                "NA",
        "mandatory_work_exp":                   "NA",
        "max_backlogs":                         "NA",
    }

    soup = get_page(url)
    if soup is None:
        return data  # return NA-filled dict if page failed to load

    # --- course name ---
    h1 = soup.find("h1")
    data["program_course_name"] = get_text(h1)

    # --- study level ---
    # the page usually says "Study level: Postgraduate" somewhere in the features block
    level_label = soup.find(string=re.compile(r"study\s*level", re.I))
    if level_label and level_label.find_parent():
        parent = level_label.find_parent()
        nxt = parent.find_next_sibling()
        if nxt:
            data["study_level"] = get_text(nxt)
        else:
            data["study_level"] = get_text(parent)
    # fallback: guess from URL
    if data["study_level"] == "NA":
        if "/pg/" in url:
            data["study_level"] = "Postgraduate"
        elif "/ug/" in url:
            data["study_level"] = "Undergraduate"

    # --- duration ---
    dur_label = soup.find(string=re.compile(r"\bduration\b", re.I))
    if dur_label:
        parent = dur_label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                data["course_duration"] = get_text(nxt)

    # --- campus / location ---
    loc_label = soup.find(string=re.compile(r"\blocation\b", re.I))
    if loc_label:
        parent = loc_label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                data["campus"] = get_text(nxt)

    # --- address (Coventry pages don't have a dedicated address field,
    #     so I'm using the standard campus address based on campus name) ---
    campus = data["campus"]
    if "London" in campus:
        data["address"] = "Coventry University London, 10 Coventry Street, London, W1D 6NR, United Kingdom"
    elif "Scarborough" in campus:
        data["address"] = "CU Scarborough, Ashburn Road, Scarborough, YO11 2JW, United Kingdom"
    else:
        # default to main Coventry campus
        data["address"] = "Coventry University, Priory Street, Coventry, CV1 5FB, United Kingdom"

    # --- start dates / intakes ---
    start_label = soup.find(string=re.compile(r"start\s*date", re.I))
    if start_label:
        parent = start_label.find_parent()
        if parent:
            nxt = parent.find_next_sibling()
            if nxt:
                data["all_intakes_available"] = get_text(nxt)

    # --- tuition fees ---
    # The fee info is usually in a paragraph mentioning tuition/fees/£
    data["yearly_tuition_fee"] = search_text(soup, ["tuition fee", "course fee", "£", "per year"])

    # --- scholarships ---
    data["scholarship_availability"] = search_text(soup, ["scholarship", "bursary", "funding"])

    # --- GRE / GMAT ---
    data["gre_gmat_mandatory_min_score"] = search_text(soup, ["gre", "gmat"])

    # --- entry requirements section ---
    # grab the whole entry requirements section as one block
    entry_h = soup.find(["h2", "h3"], string=re.compile(r"entry\s*req", re.I))
    entry_block = ""
    if entry_h:
        sibling = entry_h.find_next_sibling()
        chunks = []
        while sibling and sibling.name not in ["h2", "h3"]:
            chunks.append(sibling.get_text(" ", strip=True))
            sibling = sibling.find_next_sibling()
        entry_block = " | ".join(chunks)

    # --- academic entry requirement / GPA ---
    data["ug_academic_min_gpa"] = search_text(soup, ["honours degree", "2:2", "2.2", "bachelor"])

    # --- IELTS ---
    ielts = search_text(soup, ["ielts", "IELTS"])
    if ielts == "NA" and entry_block:
        m = re.search(r"ielts[^.;]{0,250}", entry_block, re.I)
        if m:
            ielts = m.group(0).strip()
    data["min_ielts"] = ielts

    # --- TOEFL ---
    data["min_toefl"] = search_text(soup, ["toefl", "TOEFL"])

    # --- PTE ---
    data["min_pte"] = search_text(soup, ["pte", "pearson test"])

    # --- Duolingo ---
    data["min_duolingo"] = search_text(soup, ["duolingo"])

    # --- English waiver (MOI) ---
    data["english_waiver_moi"] = search_text(
        soup, ["medium of instruction", "english waiver", "pre-sessional english"]
    )

    # --- mandatory documents ---
    data["mandatory_documents_required"] = search_text(
        soup, ["personal statement", "reference letter", "transcript", "supporting document", "what you need to apply"]
    )

    # --- work experience ---
    data["mandatory_work_exp"] = search_text(
        soup, ["work experience", "professional experience", "years of experience"]
    )

    print(f"  Done: {data['program_course_name']}")
    return data


# ---- run ----

def main():
    print("=" * 50)
    print("Coventry University Scraper")
    print("=" * 50)

    course_urls = get_dynamic_course_urls()
    if not course_urls:
        print("No URLs to scrape. Exiting.")
        return

    results = []

    for i, url in enumerate(course_urls, 1):
        print(f"\n[{i}/{len(course_urls)}] Scraping ...")
        course = scrape_course(url)
        results.append(course)

        # wait a couple seconds between requests to be polite
        if i < len(course_urls):
            time.sleep(DELAY_BETWEEN_REQUESTS)

    # save to JSON
    output_file = "coventry_courses.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*50}")
    print(f"Saved {len(results)} courses to {output_file}")
    print("=" * 50)


if __name__ == "__main__":
    main()
