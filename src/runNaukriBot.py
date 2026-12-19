'''Naukri entry point. Reuses config/search.py terms and filters.

Defaults are safe: dry-run on, pause before submit on (config/naukri.py).
Run:  python src/runNaukriBot.py
'''
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.search import search_terms, search_location, bad_words
from config.naukri import (
    naukri_pause_before_submit,
    naukri_dry_run,
    naukri_max_applies_per_run,
    naukri_experience_min,
    naukri_freshness_days,
    naukri_extra_bad_words,
    naukri_screening_answers,
    naukri_profile_dir,
)
from modules.naukri import (
    build_search_url,
    parse_job_cards,
    job_matches,
    login,
    apply_to_job,
)


def main():
    # Dedicated persistent profile so the Naukri login is reused.
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    options = Options()
    profile_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), naukri_profile_dir)
    os.makedirs(profile_path, exist_ok=True)
    options.add_argument(f'--user-data-dir={profile_path}')
    driver = webdriver.Chrome(options=options)
    driver.maximize_window()
    try:
        login(driver)
        applied = 0
        seen = set()
        for term in search_terms:
            url = build_search_url(
                term, search_location,
                experience_min=naukri_experience_min,
                freshness_days=naukri_freshness_days)
            driver.get(url)
            jobs = parse_job_cards(driver.page_source)
            print(f"{term}: {len(jobs)} jobs found")
            for job in jobs:
                if job.url in seen:
                    continue
                seen.add(job.url)
                if not job_matches(job, bad_words, naukri_extra_bad_words):
                    print(f"  skip (filter): {job.title} @ {job.company}")
                    continue
                if applied >= naukri_max_applies_per_run:
                    print("Reached max applies for this run.")
                    return
                status = apply_to_job(
                    driver, job,
                    answers=naukri_screening_answers,
                    pause_before_submit=naukri_pause_before_submit,
                    dry_run=naukri_dry_run)
                print(f"  {status}: {job.title} @ {job.company}")
                if status == "applied":
                    applied += 1
    finally:
        driver.quit()


if __name__ == "__main__":
    main()
