import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
import types
import unittest
import csv
import tempfile
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock


def _install_fake_open_chrome():
    fake = types.ModuleType("modules.open_chrome")
    fake.driver = None
    fake.actions = None
    fake.wait = None
    fake.options = None
    fake.linkedIn_tab = None
    fake.tabs_count = 1
    sys.modules["modules.open_chrome"] = fake


_install_fake_open_chrome()

import runAiBot  # noqa: E402


class FakeActions:
    def __init__(self):
        self.calls = []

    def send_keys(self, *keys):
        self.calls.append(("send_keys", keys))
        return self

    def perform(self):
        self.calls.append(("perform", None))


class FakeDriver:
    def __init__(self):
        self.current_url = "https://www.linkedin.com/jobs/view/123"
        self.state = 0
        self.window_handles = ["main"]
        self.current_window_handle = "main"

    @property
    def page_source(self):
        if self.state >= 3:
            return "application submitted done"
        return "job page"


class FakeSwitchTo:
    def __init__(self, driver):
        self.driver = driver

    def new_window(self, kind):
        self.driver.current_window_handle = "revisit"
        self.driver.window_handles.append("revisit")

    def window(self, handle):
        self.driver.current_window_handle = handle


class FakeElement:
    def __init__(self, click_log, label=""):
        self.click_log = click_log
        self.label = label

    def click(self):
        self.click_log.append(self.label or "click")


class RevisitDriver(FakeDriver):
    def __init__(self, click_log):
        super().__init__()
        self.click_log = click_log
        self.switch_to = FakeSwitchTo(self)

    def get(self, url):
        self.current_url = url

    def close(self):
        self.current_window_handle = "main"

    def find_element(self, by, xpath):
        if "jobs-apply-button" in xpath:
            return FakeElement(self.click_log, "easy-apply-button")
        raise Exception(f"Unexpected xpath: {xpath}")


class FakeModal:
    pass


class EasyApplyFlowTests(unittest.TestCase):
    def setUp(self):
        self.orig_runAiBot_attrs = {
            "wait": runAiBot.wait,
            "buffer": runAiBot.buffer,
            "follow_company": runAiBot.follow_company,
            "screenshot": runAiBot.screenshot,
            "critical_error_log": runAiBot.critical_error_log,
            "find_by_class": runAiBot.find_by_class,
            "wait_span_click": runAiBot.wait_span_click,
            "answer_questions": runAiBot.answer_questions,
            "upload_resume": runAiBot.upload_resume,
            "submitted_jobs": runAiBot.submitted_jobs,
            "failed_job": runAiBot.failed_job,
            "process_easy_apply_on_current_job": runAiBot.process_easy_apply_on_current_job,
            "complete_easy_apply_modal": runAiBot.complete_easy_apply_modal,
            "get_applied_job_ids": runAiBot.get_applied_job_ids,
            "try_find_by_classes": runAiBot.try_find_by_classes,
            "log_revisit_event_to_markdown": runAiBot.log_revisit_event_to_markdown,
            "print_lg": runAiBot.print_lg,
            "failed_file_name": runAiBot.failed_file_name,
            "driver": runAiBot.driver,
            "pause_before_submit": runAiBot.pause_before_submit,
            "pause_at_failed_question": runAiBot.pause_at_failed_question,
            "useNewResume": runAiBot.useNewResume,
            "default_resume_path": runAiBot.default_resume_path,
        }

        self.driver = FakeDriver()
        self.actions = FakeActions()
        self.modal = FakeModal()
        self.click_log = []
        self.answer_calls = []
        self.upload_calls = []
        self.submitted_calls = []
        self.failed_calls = []

        runAiBot.driver = self.driver
        runAiBot.actions = self.actions
        runAiBot.pause_before_submit = False
        runAiBot.pause_at_failed_question = False
        runAiBot.useNewResume = True
        runAiBot.default_resume_path = "resume.pdf"
        runAiBot.wait = Mock(until=lambda *args, **kwargs: self.modal)
        runAiBot.buffer = lambda *args, **kwargs: None
        runAiBot.follow_company = lambda *args, **kwargs: None
        runAiBot.screenshot = lambda *args, **kwargs: "shot.png"
        runAiBot.critical_error_log = lambda *args, **kwargs: None
        runAiBot.pyautogui.confirm = Mock(return_value="Submit Application")
        runAiBot.pyautogui.alert = Mock()

        def fake_find_by_class(driver, class_name, time=5.0):
            self.assertEqual(class_name, "jobs-easy-apply-modal")
            return self.modal

        runAiBot.find_by_class = fake_find_by_class

        def fake_answer_questions(modal, questions_list, work_location, job_description=None):
            self.answer_calls.append(
                {
                    "work_location": work_location,
                    "job_description": job_description,
                    "questions_before": set(questions_list),
                }
            )
            return questions_list

        runAiBot.answer_questions = fake_answer_questions

        def fake_upload_resume(modal, resume):
            self.upload_calls.append(resume)
            return True, "uploaded-resume.pdf"

        runAiBot.upload_resume = fake_upload_resume

        def fake_submitted_jobs(*args, **kwargs):
            self.submitted_calls.append((args, kwargs))

        runAiBot.submitted_jobs = fake_submitted_jobs
        runAiBot.failed_job = lambda *args, **kwargs: self.failed_calls.append((args, kwargs))

        def fake_wait_span_click(target, text, time=5.0, click=True, scroll=True, scrollTop=False):
            if target is self.modal:
                buttons = {
                    0: {"Next"},
                    1: {"Review"},
                    2: {"Submit application"},
                    3: {"Done"},
                }.get(self.driver.state, set())
            else:
                buttons = set()

            if text not in buttons:
                return False

            if click:
                self.click_log.append(text)
                if text == "Next":
                    self.driver.state = 1
                elif text == "Review":
                    self.driver.state = 2
                elif text == "Submit application":
                    self.driver.state = 3
                elif text == "Done":
                    self.driver.state = 4
            return object()

        runAiBot.wait_span_click = fake_wait_span_click

    def tearDown(self):
        for name, value in self.orig_runAiBot_attrs.items():
            setattr(runAiBot, name, value)

    def test_multi_step_modal_submits_successfully(self):
        result = runAiBot.complete_easy_apply_modal(
            job_id="123",
            title="AI Engineer",
            company="Acme",
            work_location="Remote",
            work_style="Remote",
            description="Build systems",
            experience_required=3,
            skills=["Python"],
            hr_name="Unknown",
            hr_link="Unknown",
            resume="Previous resume",
            reposted=False,
            date_listed=datetime(2026, 4, 8, 10, 0, 0),
            job_link="https://www.linkedin.com/jobs/view/123",
            application_link="Easy Applied",
            questions_list=set(),
            connect_request="",
        )

        date_applied, resume, questions = result
        self.assertIsInstance(date_applied, datetime)
        self.assertEqual(resume, "uploaded-resume.pdf")
        self.assertEqual(questions, set())
        self.assertEqual(self.click_log, ["Next", "Review", "Submit application", "Done"])
        self.assertEqual(self.upload_calls, ["resume.pdf"])

    def test_direct_submit_modal_submits_without_next_review(self):
        self.driver.state = 2

        def direct_wait_span_click(target, text, time=5.0, click=True, scroll=True, scrollTop=False):
            if target is self.modal:
                buttons = {2: {"Submit application"}, 3: {"Done"}}.get(self.driver.state, set())
            else:
                buttons = set()
            if text not in buttons:
                return False
            if click:
                self.click_log.append(text)
                if text == "Submit application":
                    self.driver.state = 3
                elif text == "Done":
                    self.driver.state = 4
            return object()

        runAiBot.wait_span_click = direct_wait_span_click

        result = runAiBot.complete_easy_apply_modal(
            job_id="124",
            title="AI Engineer",
            company="Acme",
            work_location="Remote",
            work_style="Remote",
            description="Build systems",
            experience_required=3,
            skills=["Python"],
            hr_name="Unknown",
            hr_link="Unknown",
            resume="Previous resume",
            reposted=False,
            date_listed=datetime(2026, 4, 8, 10, 0, 0),
            job_link="https://www.linkedin.com/jobs/view/124",
            application_link="Easy Applied",
            questions_list=set(),
            connect_request="",
        )

        date_applied, resume, questions = result
        self.assertIsInstance(date_applied, datetime)
        self.assertEqual(resume, "uploaded-resume.pdf")
        self.assertEqual(questions, set())
        self.assertEqual(self.click_log, ["Submit application", "Done"])

    def test_wrapper_logs_successful_submission(self):
        def fake_complete_easy_apply_modal(**kwargs):
            return datetime(2026, 4, 8, 10, 0, 0), "uploaded-resume.pdf", set()

        runAiBot.complete_easy_apply_modal = fake_complete_easy_apply_modal

        success, date_applied, resume, application_link = runAiBot.process_easy_apply_on_current_job(
            job_id="125",
            title="AI Engineer",
            company="Acme",
            work_location="Remote",
            work_style="Remote",
            description="Build systems",
            experience_required=3,
            skills=["Python"],
            hr_name="Unknown",
            hr_link="Unknown",
            resume="Previous resume",
            reposted=False,
            date_listed=datetime(2026, 4, 8, 10, 0, 0),
            job_link="https://www.linkedin.com/jobs/view/125",
            application_link="Easy Applied",
            questions_list=set(),
            connect_request="",
        )

        self.assertTrue(success)
        self.assertEqual(date_applied, datetime(2026, 4, 8, 10, 0, 0))
        self.assertEqual(resume, "uploaded-resume.pdf")
        self.assertEqual(application_link, "Easy Applied")
        self.assertEqual(len(self.submitted_calls), 1)
        self.assertEqual(len(self.failed_calls), 0)

    def test_revisit_flow_skips_stale_and_processes_fresh_failed_job(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            failed_csv = Path(tmpdir) / "failed.csv"
            with failed_csv.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f,
                    fieldnames=[
                        "Job ID",
                        "Job Link",
                        "Resume Tried",
                        "Date listed",
                        "Date Tried",
                        "Assumed Reason",
                        "Stack Trace",
                        "External Job link",
                        "Screenshot Name",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "Job ID": "111",
                        "Job Link": "https://www.linkedin.com/jobs/view/111",
                        "Resume Tried": "Previous resume",
                        "Date listed": "2026-04-01 10:00:00",
                        "Date Tried": "2026-04-08 10:00:00",
                        "Assumed Reason": "Problem in Easy Applying",
                        "Stack Trace": "x",
                        "External Job link": "",
                        "Screenshot Name": "",
                    }
                )
                writer.writerow(
                    {
                        "Job ID": "222",
                        "Job Link": "https://www.linkedin.com/jobs/view/222",
                        "Resume Tried": "Previous resume",
                        "Date listed": "2026-04-10 10:00:00",
                        "Date Tried": "2026-04-11 10:00:00",
                        "Assumed Reason": "Problem in Easy Applying",
                        "Stack Trace": "x",
                        "External Job link": "",
                        "Screenshot Name": "",
                    }
                )

            log_events = []
            process_calls = []
            visit_clicks = []

            runAiBot.failed_file_name = str(failed_csv)
            runAiBot.get_applied_job_ids = lambda: set()
            runAiBot.print_lg = lambda *args, **kwargs: None
            runAiBot.buffer = lambda *args, **kwargs: None
            runAiBot.try_find_by_classes = lambda *args, **kwargs: (_ for _ in ()).throw(ValueError("no card"))
            runAiBot.find_by_class = lambda driver, class_name, time=5.0: False if class_name == "jobs-s-apply__application-link" else self.modal
            runAiBot.log_revisit_event_to_markdown = lambda status, company, title, job_link, details, date_listed=None, date_processed=None: log_events.append(
                {
                    "status": status,
                    "company": company,
                    "title": title,
                    "job_link": job_link,
                    "details": details,
                }
            )
            runAiBot.process_easy_apply_on_current_job = lambda **kwargs: (
                process_calls.append(kwargs) or True,
                datetime(2026, 4, 12, 10, 0, 0),
                "uploaded-resume.pdf",
                "Easy Applied",
            )
            runAiBot.driver = RevisitDriver(visit_clicks)
            runAiBot.driver.window_handles = ["main"]
            runAiBot.driver.current_window_handle = "main"

            runAiBot.revisit_failed_jobs()

            self.assertTrue(any(e["status"] == "Skipped Stale" for e in log_events))
            self.assertTrue(any(e["status"] == "Applied" for e in log_events))
            self.assertEqual(len(process_calls), 1)
            self.assertEqual(process_calls[0]["job_id"], "222")

            with failed_csv.open("r", encoding="utf-8") as f:
                remaining = f.read().strip()
            self.assertEqual(remaining, "")


if __name__ == "__main__":
    unittest.main()
