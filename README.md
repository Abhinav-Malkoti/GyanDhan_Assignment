# Coventry University Course Scraper

A Python scraper that extracts structured data for 5 courses from the official Coventry University website (`https://www.coventry.ac.uk`).

---

## Files

```
submission/
├── scraper.py              # main script — run this
├── requirements.txt        # dependencies
├── README.md               # this file
└── coventry_courses.json   # output (gets created when you run the scraper)
```

---

## Setup

Make sure Python 3.8+ is installed, then:

```bash
pip install -r requirements.txt
```

---

## How to Run

```bash
python scraper.py
```

The script will fetch each of the 5 course pages one by one, print progress to the terminal, and write `coventry_courses.json` when done.

---

# Problem Faced & Resolution

Initially I assumed the A-Z postgraduate course listing page was fully JavaScript-rendered, so I resorted to hardcoding 5 course URLs directly in the script.
After looking more carefully at the raw page source (Ctrl+U in the browser), I noticed the <a> tags with /course-structure/ hrefs are actually present in the static HTML — they just come with query parameters like ?term=2026-27 attached. BeautifulSoup was finding them fine; I just hadn't cleaned the URLs properly before deduplicating.
I fixed this by stripping everything after the ? before adding URLs to the list:
  ` pythonhref = href.split("?")[0].rstrip("/") + "/" `
After that fix the scraper dynamically crawls the A-Z page, extracts all course links, deduplicates them, and picks the first 5 — no hardcoding needed. The script is now fully dynamic end-to-end.


## How It Works
I used requests to download pages and BeautifulSoup to parse the HTML.
The scraper starts by crawling the official A-Z postgraduate listing page `(/study-at-coventry/postgraduate-study/az-course-list/)` and pulling all `<a>` tags whose href contains `/course-structure/`. Query parameters like `?term=2026-27` are stripped from each URL before deduplication, so the same course isn't counted twice across different year entries. The first 5 unique course URLs found are used.
For each course page the scraper then downloads the HTML, searches for the relevant fields using `soup.find()` and keyword-based text search, and stores everything in a dictionary. Fields that aren't present on the page are set to "NA".

---


**The 5 courses scraped:**

1.	Accounting and Financial Management MSc
2.	Adult Nursing (pre-registration) MSc
3.	Advanced Aerospace Engineering MSc
4.	Advanced Clinical Practice MSc
5.	Advanced Mechanical Engineering MSc


For each course page the scraper:
- Downloads the HTML
- Finds the relevant text using `soup.find()` and keyword searches
- Stores everything in a dictionary
- Saves all 5 dictionaries as a JSON array

Fields that aren't on the page are left as `"NA"`. The script won't crash if a field is missing — it just moves on.

---

## Output Format

`coventry_courses.json` is a JSON array with one object per course. Example:

```json
[
  {
    "program_course_name": "Accounting and Financial Management MSc",
    "university_name": "Coventry University",
    "course_website_url": "https://www.coventry.ac.uk/course-structure/pg/cbl/accounting-and-financial-management-msc/",
    "campus": "Coventry University (Coventry)",
    "country": "United Kingdom",
    "address": "Coventry University, Priory Street, Coventry, CV1 5FB, United Kingdom",
    "study_level": "Postgraduate",
    "course_duration": "1 year full-time",
    "all_intakes_available": "March 2026 May 2026 July 2026",
    "yearly_tuition_fee": "...",
    "min_ielts": "IELTS Academic 6.5 overall with no component below 5.5",
    ...
  }
]
```

Fields like `gre_gmat_mandatory_min_score`, `max_backlogs`, `min_duolingo` etc. are set to `"NA"` because Coventry University does not mention them on their course pages. Raw text is used for fields like `yearly_tuition_fee` and `ug_academic_min_gpa` — no reformatting applied.

---

## Dependencies

| Package | Version | Why |
|---|---|---|
| requests | 2.31.0 | HTTP requests |
| beautifulsoup4 | 4.12.3 | HTML parsing |
| lxml | 5.2.2 | Parser backend for BeautifulSoup |

---

## Notes

- All data is scraped only from `coventry.ac.uk`. No third-party sites used.
- A 2-second delay is added between requests to avoid hammering the server.
- The script handles errors gracefully — if a page fails to load, it returns an NA-filled record and continues.
