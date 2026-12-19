'''Naukri site adapter for the auto job applier.

Reuses the shared search configuration (config/search.py) and adds
Naukri-specific search URL building, job-card parsing, screening-question
answering and the apply flow. Parsing/URL/answer logic is pure Python so it
can be unit-tested without a browser; Selenium is only imported inside the
browser-driving functions.
'''
import os
import re
import time
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import quote_plus

NAUKRI_BASE = "https://www.naukri.com"
NAUKRI_LOGIN_URL = "https://www.naukri.com/nlogin/login"


@dataclass
class NaukriJob:
    title: str
    company: str
    url: str
    location: str = ""
    experience: str = ""
    salary: str = ""
    posted: str = ""
    tags: list = field(default_factory=list)


def build_search_url(term, location="India", experience_min=None,
                     experience_max=None, freshness_days=None):
    '''Build a Naukri search URL for a keyword + location.'''
    slug_term = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")
    slug_loc = re.sub(r"[^a-z0-9]+", "-", location.lower()).strip("-")
    url = f"{NAUKRI_BASE}/{slug_term}-jobs-in-{slug_loc}"
    params = [f"k={quote_plus(term)}"]
    if experience_min is not None:
        params.append(f"experience={experience_min}")
    if freshness_days:
        params.append(f"jobAge={freshness_days}")
    return url + "?" + "&".join(params)


class _JobCardParser(HTMLParser):
    '''Extract job cards from Naukri search-result HTML.

    Naukri renders cards as <article class="jobTuple ..."> (older) or
    <div class="srp-jobtuple-wrapper"> (newer). We collect title/company/
    location/experience/salary text and the job link from either shape.
    '''

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.jobs = []
        self._card = None
        self._depth = 0
        self._capture = None  # (field_name, tag)

    def _is_card_start(self, tag, attrs):
        cls = dict(attrs).get("class", "")
        return "jobTuple" in cls or "srp-jobtuple-wrapper" in cls

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        cls = attr.get("class", "")
        if self._card is None and self._is_card_start(tag, attrs):
            self._card = {"title": "", "company": "", "url": "",
                          "location": "", "experience": "", "salary": "",
                          "posted": "", "tags": []}
            self._depth = 1
            return
        if self._card is None:
            return
        self._depth += 1
        if tag == "a" and ("title" in cls or "job-listings" in cls):
            self._card["url"] = attr.get("href", "")
            self._capture = ("title", tag)
        elif "comp-name" in cls or "subTitle" in cls:
            self._capture = ("company", tag)
        elif "locWdth" in cls or "loc" in cls.split():
            self._capture = ("location", tag)
        elif "expwdth" in cls or "exp" in cls.split():
            self._capture = ("experience", tag)
        elif "sal" in cls.split() or "salary" in cls:
            self._capture = ("salary", tag)
        elif "job-post-day" in cls or "postDate" in cls:
            self._capture = ("posted", tag)
        elif tag == "li" and "tag-li" in cls:
            self._capture = ("tag", tag)

    def handle_data(self, data):
        if self._card is not None and self._capture:
            text = data.strip()
            if not text:
                return
            name = self._capture[0]
            if name == "tag":
                self._card["tags"].append(text)
            elif not self._card[name]:
                self._card[name] = text

    def handle_endtag(self, tag):
        if self._card is None:
            return
        if self._capture and self._capture[1] == tag:
            self._capture = None
        self._depth -= 1
        if self._depth <= 0:
            if self._card["title"] and self._card["url"]:
                self.jobs.append(NaukriJob(**self._card))
            self._card = None
            self._capture = None


def parse_job_cards(html):
    '''Parse Naukri search-result HTML into a list of NaukriJob.'''
    parser = _JobCardParser()
    parser.feed(html or "")
    return parser.jobs


def job_matches(job, bad_words=(), extra_bad_words=()):
    '''Return False if the job hits any bad-word filter.'''
    haystack = " ".join([job.title, job.company, job.location,
                         " ".join(job.tags)]).lower()
    for word in list(bad_words) + list(extra_bad_words):
        if word and word.lower() in haystack:
            return False
    return True


def answer_screening_question(question, answers):
    '''Return a configured answer for a screening question, or None.

    Matching is case-insensitive substring on the question text; empty
    configured answers are treated as unanswered.
    '''
    q = (question or "").lower()
    for key, value in (answers or {}).items():
        if key.lower() in q and str(value).strip():
            return str(value).strip()
    return None


def already_applied(html):
    '''Detect Naukri's already-applied state on a job page.'''
    text = re.sub(r"<[^>]+>", " ", html or "").lower()
    return "already applied" in text or "applied on" in text


# ---------------------------------------------------------------------------
# Browser-driving flow (Selenium imported lazily)
# ---------------------------------------------------------------------------

def is_logged_in(driver):
    html = (driver.page_source or '').lower()
    return 'logout' in html or 'my naukri' in html or 'view profile' in html


def login(driver, username=None, password=None, manual_pause=True):
    '''Log in to Naukri, or pause for manual login if no credentials.

    Credentials come from arguments or NAUKRI_USERNAME/NAUKRI_PASSWORD env
    vars. They are never read from config files.
    '''
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    username = username or os.getenv("NAUKRI_USERNAME")
    password = password or os.getenv("NAUKRI_PASSWORD")
    driver.get(NAUKRI_BASE)
    time.sleep(2)
    if is_logged_in(driver):
        return  # session reused from persistent profile
    driver.get(NAUKRI_LOGIN_URL)
    if not (username and password):
        if manual_pause:
            input("Log in to Naukri in the browser, then press Enter here...")
        return
    wait = WebDriverWait(driver, 20)
    user_field = wait.until(EC.presence_of_element_located(
        (By.CSS_SELECTOR, "input[placeholder*='Email'], input[type='text']")))
    user_field.send_keys(username)
    pass_field = driver.find_element(By.CSS_SELECTOR, "input[type='password']")
    pass_field.send_keys(password)
    driver.find_element(
        By.CSS_SELECTOR, "button[type='submit'], .loginButton").click()
    time.sleep(3)


def apply_to_job(driver, job, answers=None, pause_before_submit=True,
                 dry_run=True):
    '''Open a job page and apply. Returns a status string.

    Statuses: dry_run, already_applied, applied, needs_manual_input,
    apply_button_not_found.
    '''
    from selenium.webdriver.common.by import By
    from selenium.common.exceptions import NoSuchElementException

    driver.get(job.url)
    time.sleep(2)
    if already_applied(driver.page_source):
        return "already_applied"
    if dry_run:
        return "dry_run"
    try:
        button = driver.find_element(
            By.CSS_SELECTOR,
            "button.apply-button, #apply-button, button[class*='apply']")
    except NoSuchElementException:
        return "apply_button_not_found"
    if pause_before_submit:
        confirm = input(
            f"Apply to '{job.title}' at {job.company}? [y/N] ")
        if confirm.strip().lower() != "y":
            return "needs_manual_input"
    button.click()
    time.sleep(2)
    # Screening questions, if any, appear in a drawer/modal.
    for field_el in driver.find_elements(
            By.CSS_SELECTOR, ".chatbot_Drawer input, .apply-modal input"):
        label = field_el.get_attribute("placeholder") or ""
        answer = answer_screening_question(label, answers)
        if answer:
            field_el.send_keys(answer)
        elif pause_before_submit:
            return "needs_manual_input"
    return "applied"
