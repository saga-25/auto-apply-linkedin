import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from modules.naukri import (
    build_search_url,
    parse_job_cards,
    job_matches,
    answer_screening_question,
    already_applied,
    NaukriJob,
)

SAMPLE_HTML = """
<div class="srp-jobtuple-wrapper">
  <div class="row1"><a class="title" href="https://www.naukri.com/job-listings-genai-architect-acme-123">GenAI Architect</a></div>
  <div class="row2"><span class="comp-name">Acme AI</span></div>
  <div class="row3"><span class="expwdth">8-12 Yrs</span><span class="sal">30-45 Lacs PA</span><span class="locWdth">Bengaluru</span></div>
  <ul><li class="tag-li">LLM</li><li class="tag-li">Agents</li></ul>
  <span class="job-post-day">2 Days Ago</span>
</div>
<article class="jobTuple">
  <a class="title" href="https://www.naukri.com/job-listings-php-dev-beta-456">PHP Developer</a>
  <span class="subTitle">Beta Ltd</span>
  <span class="loc">Pune</span>
</article>
"""


class TestNaukriAdapter(unittest.TestCase):
    def test_build_search_url(self):
        url = build_search_url("GenAI architect", "India", freshness_days=7)
        self.assertIn("/genai-architect-jobs-in-india", url)
        self.assertIn("k=GenAI+architect", url)
        self.assertIn("jobAge=7", url)

    def test_parse_job_cards(self):
        jobs = parse_job_cards(SAMPLE_HTML)
        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0].title, "GenAI Architect")
        self.assertEqual(jobs[0].company, "Acme AI")
        self.assertEqual(jobs[0].location, "Bengaluru")
        self.assertEqual(jobs[0].experience, "8-12 Yrs")
        self.assertIn("LLM", jobs[0].tags)
        self.assertEqual(jobs[1].company, "Beta Ltd")

    def test_bad_word_filter(self):
        jobs = parse_job_cards(SAMPLE_HTML)
        self.assertTrue(job_matches(jobs[0], bad_words=["PHP"]))
        self.assertFalse(job_matches(jobs[1], bad_words=["PHP"]))

    def test_screening_answers(self):
        answers = {"notice period": "30 days", "current ctc": ""}
        self.assertEqual(
            answer_screening_question("What is your Notice Period?", answers),
            "30 days")
        self.assertIsNone(
            answer_screening_question("Current CTC?", answers))
        self.assertIsNone(
            answer_screening_question("Favourite colour?", answers))

    def test_already_applied(self):
        self.assertTrue(already_applied("<div>Already Applied</div>"))
        self.assertFalse(already_applied("<button>Apply</button>"))


if __name__ == "__main__":
    unittest.main()
