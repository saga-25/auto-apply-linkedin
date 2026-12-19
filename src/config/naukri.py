# Naukri adapter settings. Credentials are NEVER stored here:
# set NAUKRI_USERNAME / NAUKRI_PASSWORD environment variables, or leave them
# unset and log in manually when the browser pauses.

# Safety first: review each application before it is submitted.
naukri_pause_before_submit = True

# Dry run: search and list matching jobs, never click Apply.
naukri_dry_run = True

# Max applications per run (Naukri rate-limits aggressive automation).
naukri_max_applies_per_run = 20

# Minimum / maximum experience filter in years (None = no filter).
naukri_experience_min = None
naukri_experience_max = None

# Freshness filter: jobs posted within this many days (None = any).
naukri_freshness_days = 7

# Skip jobs whose title/company/description contains any of these
# (in addition to bad_words from config/search.py).
naukri_extra_bad_words = []

# Answers for common Naukri screening questions, matched case-insensitively
# as substrings. Fill these in; unanswered questions pause for manual input
# when naukri_pause_before_submit is True.
naukri_screening_answers = {
    "notice period": "60 days",
    "current ctc": "7500000",
    "expected ctc": "10000000",
    "total experience": "10",
    "relevant experience": "5",
    "current location": "Bangalore",
    "preferred location": "Bangalore / Pune / Hyderabad / Remote",
    "willing to relocate": "Yes",
}
