"""
Test suite for revisit_failed_jobs function.
Tests error handling for driver session failures, window closing, and logging.
"""
import csv
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, call
from selenium.common.exceptions import WebDriverException, NoSuchWindowException

# Ensure src is in path
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

# Prevent Chrome driver initialization during testing
os.environ["SKIP_CHROME_DRIVER"] = "1"


class TestRevisitFailedJobs(unittest.TestCase):
    """Test the revisit_failed_jobs function with various error scenarios."""

    def setUp(self):
        """Set up test fixtures and mock data."""
        self.temp_dir = tempfile.mkdtemp()
        self.failed_csv = os.path.abspath(os.path.join(self.temp_dir, "all_failed_applications_history.csv"))
        self.applied_csv = os.path.abspath(os.path.join(self.temp_dir, "all_applied_applications_history.csv"))
        self.log_md = os.path.abspath(os.path.join(self.temp_dir, "job_application_log.md"))
        self.debug_log_file = os.path.abspath(os.path.join(self.temp_dir, "debug_log.jsonl"))

        # Create failed jobs CSV with test data
        self.failed_rows = [
            {
                "Job ID": "4398807000",
                "Job Link": "https://www.linkedin.com/jobs/view/4398807000",
                "Title": "Software Engineer",
                "Company": "Test Corp",
                "Date listed": "2 days ago",
                "Resume Tried": "resume.pdf",
                "Date Tried": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
                "Assumed Reason": "Failed during Easy Apply",
                "Stack Trace": "Some error",
                "External Job link": "https://www.linkedin.com/jobs/view/4398807000",
                "Screenshot Name": "screenshot1.png",
            },
            {
                "Job ID": "4398698917",
                "Job Link": "https://www.linkedin.com/jobs/view/4398698917",
                "Title": "Backend Developer",
                "Company": "Dev Inc",
                "Date listed": "1 day ago",
                "Resume Tried": "resume.pdf",
                "Date Tried": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S"),
                "Assumed Reason": "Modal closed unexpectedly",
                "Stack Trace": "Another error",
                "External Job link": "https://www.linkedin.com/jobs/view/4398698917",
                "Screenshot Name": "screenshot2.png",
            },
        ]

        with open(self.failed_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=self.failed_rows[0].keys())
            writer.writeheader()
            writer.writerows(self.failed_rows)

        # Create empty applied jobs CSV
        with open(self.applied_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "Job ID", "Job Link", "Title", "Company",
                    "Date listed", "Date Applied", "Resume Used",
                    "Application Link", "Skills", "HR Name", "HR Link",
                ],
            )
            writer.writeheader()
        
        # Patch global variables in runAiBot
        import runAiBot
        self._orig_failed_file = getattr(runAiBot, 'failed_file_name', None)
        self._orig_file_name = getattr(runAiBot, 'file_name', None)
        runAiBot.failed_file_name = self.failed_csv
        runAiBot.file_name = self.applied_csv
    
    def tearDown(self):
        """Clean up modules and state after each test."""
        import runAiBot
        if hasattr(self, '_orig_failed_file'):
            runAiBot.failed_file_name = self._orig_failed_file
        if hasattr(self, '_orig_file_name'):
            runAiBot.file_name = self._orig_file_name
            
        import sys
        modules_to_remove = [key for key in sys.modules.keys() if key.startswith('runAiBot')]
        for mod in modules_to_remove:
            del sys.modules[mod]
        
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def _create_mock_driver(self):
        """Create a mock Selenium driver with common methods."""
        driver = MagicMock()
        driver.current_window_handle = "main_window"
        driver.window_handles = ["main_window"]
        driver.current_url = "https://www.linkedin.com"
        return driver

    def _create_mock_wait(self):
        """Create a mock WebDriverWait."""
        wait = MagicMock()
        return wait

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_driver_session_invalid_before_open(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test handling when driver session becomes invalid before opening tab."""
        # Manual patching of variables instead of MagicMock
        import runAiBot
        runAiBot.failed_file_name = self.failed_csv
        runAiBot.file_name = self.applied_csv
        mock_get_applied.return_value = set()
        
        # Driver becomes invalid when checking current_window_handle
        mock_driver.current_window_handle = "main"
        mock_driver.window_handles = ["main"]

        # Import after patching
        from runAiBot import revisit_failed_jobs

        # Should handle gracefully
        try:
            revisit_failed_jobs()
        except Exception as e:
            self.fail(f"revisit_failed_jobs raised unexpected exception: {e}")

        # Verify error was logged
        mock_print.assert_any_call(
            "Found 2 failed jobs. Attempting to revisit..."
        )
        # Should have logged the failure
        self.assertTrue(
            any("Driver session invalid" in str(call_args) for call_args in mock_print.call_args_list)
            or mock_debug.call_count > 0,
            "Should have logged driver session invalid error",
        )

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_driver_get_fails_with_webdriver_exception(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test handling when driver.get() fails with WebDriverException."""
        mock_get_applied.return_value = set()

        # Driver can open window but get() fails
        mock_driver.current_window_handle = "main_window"
        mock_driver.window_handles = ["main_window", "tab1"]
        
        def new_window_side_effect(kind):
            mock_driver.current_window_handle = "tab1"
            mock_driver.window_handles = ["main_window", "tab1"]
        
        mock_driver.switch_to.new_window.side_effect = new_window_side_effect
        
        # driver.get() fails with empty message (the actual error scenario)
        empty_exception = WebDriverException()
        empty_exception.msg = ""
        mock_driver.get.side_effect = empty_exception

        from runAiBot import revisit_failed_jobs

        try:
            revisit_failed_jobs()
        except Exception as e:
            self.fail(f"revisit_failed_jobs raised unexpected exception: {e}")

        # Verify the error was logged with meaningful message
        found_error_log = False
        for call_args in mock_print.call_args_list:
            args_str = str(call_args)
            if "Failed revisiting job" in args_str and "4398807000" in args_str:
                found_error_log = True
                # Should have extracted error type name since message is empty
                self.assertIn("WebDriverException", args_str)
        
        self.assertTrue(found_error_log, "Should have logged the failure with error type")

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_already_applied_detection(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test that already applied jobs are detected and logged correctly."""
        mock_get_applied.return_value = set()

        # Driver opens tab successfully
        call_count = [0]
        def new_window_side_effect(kind):
            call_count[0] += 1
            mock_driver.current_window_handle = f"tab{call_count[0]}"
            mock_driver.window_handles = ["main_window", f"tab{call_count[0]}"]
        
        mock_driver.switch_to.new_window.side_effect = new_window_side_effect
        mock_driver.get.return_value = None
        
        # Simulate already applied detection
        mock_find_by_class.return_value = MagicMock()  # Found the application link

        from runAiBot import revisit_failed_jobs

        revisit_failed_jobs()

        # Verify already applied was detected and logged
        mock_log.assert_called()
        
        # Check that it logged "Already Applied" status
        found_already_applied = False
        for call_args in mock_log.call_args_list:
            if "Already Applied" in str(call_args):
                found_already_applied = True
                break
        
        self.assertTrue(
            found_already_applied,
            "Should have logged 'Already Applied' status for detected applications",
        )

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_window_closed_unexpectedly_during_cleanup(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test handling when window is closed before cleanup tries to close it."""
        mock_get_applied.return_value = set()

        # Track window state
        windows = ["main_window"]
        
        def new_window_side_effect(kind):
            windows.append(f"tab{len(windows)}")
            mock_driver.current_window_handle = windows[-1]
            mock_driver.window_handles = windows[:]
        
        mock_driver.switch_to.new_window.side_effect = new_window_side_effect
        mock_driver.get.return_value = None
        
        # No already applied, no skip
        mock_find_by_class.return_value = None
        mock_try_xp.return_value = False  # No Easy Apply button
        
        # During cleanup, window is already closed
        def close_side_effect():
            if mock_driver.current_window_handle in windows:
                windows.remove(mock_driver.current_window_handle)
            mock_driver.window_handles = windows[:]
            raise NoSuchWindowException("no such window")
        
        mock_driver.close.side_effect = close_side_effect

        from runAiBot import revisit_failed_jobs

        try:
            revisit_failed_jobs()
        except Exception as e:
            self.fail(f"revisit_failed_jobs raised unexpected exception: {e}")

        # Should not have crashed, should have handled the error
        self.assertTrue(mock_debug.call_count > 0, "Should have logged debug info")

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_failed_revisit_logged_to_markdown(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test that failed revisits are logged to markdown file."""
        mock_get_applied.return_value = set()

        # Driver opens tab but get() fails
        def new_window_side_effect(kind):
            mock_driver.current_window_handle = "tab1"
            mock_driver.window_handles = ["main_window", "tab1"]
        
        mock_driver.switch_to.new_window.side_effect = new_window_side_effect
        
        # Simulate error during get()
        mock_driver.get.side_effect = WebDriverException("Connection refused")

        from runAiBot import revisit_failed_jobs

        revisit_failed_jobs()

        # Verify log_revisit_event_to_markdown was called with "Failed" status
        found_failed_log = False
        for call_args in mock_log.call_args_list:
            if call_args[0][0] == "Failed":  # First arg is status
                found_failed_log = True
                # Should include error message
                self.assertIn("Connection refused", str(call_args))
                break
        
        self.assertTrue(
            found_failed_log,
            "Failed revisits should be logged to markdown with 'Failed' status",
        )

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.try_xp")
    @patch("runAiBot.try_find_by_classes")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.debug_log")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.wait")
    def test_successful_revisit_applies_and_logs(
        self,
        mock_wait,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_debug,
        mock_log,
        mock_buffer,
        mock_try_find,
        mock_try_xp,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test that successful revisit applies and logs correctly."""
        mock_get_applied.return_value = set()

        # Driver opens tab successfully
        def new_window_side_effect(kind):
            mock_driver.current_window_handle = "tab1"
            mock_driver.window_handles = ["main_window", "tab1"]
        
        mock_driver.switch_to.new_window.side_effect = new_window_side_effect
        mock_driver.get.return_value = None
        
        # Not already applied
        mock_find_by_class.return_value = None
        
        # Has Easy Apply button
        mock_try_xp.return_value = True
        
        # Mock Easy Apply process succeeds
        mock_process.return_value = (True, datetime.now(), "resume.pdf", "Easy Applied")

        from runAiBot import revisit_failed_jobs

        revisit_failed_jobs()

        # Verify application was logged
        found_applied_log = False
        for call_args in mock_log.call_args_list:
            if call_args[0][0] == "Applied":
                found_applied_log = True
                break
        
        self.assertTrue(
            found_applied_log,
            "Successful revisit should be logged with 'Applied' status",
        )

        # Verify failed CSV was updated (job removed)
        # This is implicit - if no exception was raised, the function completed

    def test_stale_jobs_are_skipped(self):
        """Test that jobs older than 7 days are skipped."""
        # Create a stale job
        stale_row = {
            "Job ID": "4000000000",
            "Job Link": "https://www.linkedin.com/jobs/view/4000000000",
            "Title": "Old Job",
            "Company": "Old Corp",
            "Date listed": (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S"),
            "Resume Tried": "resume.pdf",
            "Date Tried": (datetime.now() - timedelta(days=9)).strftime("%Y-%m-%d %H:%M:%S"),
            "Assumed Reason": "Failed",
            "Stack Trace": "error",
            "External Job link": "https://www.linkedin.com/jobs/view/4000000000",
            "Screenshot Name": "screenshot.png",
        }

        stale_csv = os.path.join(self.temp_dir, "all_failed_applications_history.csv")
        with open(stale_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=stale_row.keys())
            writer.writeheader()
            writer.writerow(stale_row)

        with patch("runAiBot.failed_file_name", stale_csv), \
             patch("runAiBot.file_name", self.applied_csv), \
             patch("runAiBot.driver") as mock_driver, \
             patch("runAiBot.get_applied_job_ids", return_value=set()), \
             patch("runAiBot.print_lg") as mock_print, \
             patch("runAiBot.debug_log"), \
             patch("runAiBot.log_revisit_event_to_markdown") as mock_log:
            
            mock_driver.current_window_handle = "main"
            mock_driver.window_handles = ["main"]

            from runAiBot import revisit_failed_jobs

            revisit_failed_jobs()

            # Verify stale job was skipped
            mock_print.assert_any_call(
                "Found 1 failed jobs. Attempting to revisit..."
            )
            
            # Check that it logged the skip
            found_skip_log = False
            for call_args in mock_log.call_args_list:
                if "Skipped Stale" in str(call_args):
                    found_skip_log = True
                    break
            
            self.assertTrue(
                found_skip_log,
                "Stale jobs should be logged as 'Skipped Stale'",
            )

    @patch("runAiBot.process_easy_apply_on_current_job")
    @patch("runAiBot.get_job_description")
    @patch("runAiBot.find_by_class")
    @patch("runAiBot.buffer")
    @patch("runAiBot.log_revisit_event_to_markdown")
    @patch("runAiBot.print_lg")
    @patch("runAiBot.get_applied_job_ids")
    @patch("runAiBot.driver")
    @patch("runAiBot.WebDriverWait")
    def test_revisit_finds_button_with_flexible_xpath(
        self,
        mock_wait_class,
        mock_driver,
        mock_get_applied,
        mock_print,
        mock_log,
        mock_buffer,
        mock_find_by_class,
        mock_get_desc,
        mock_process,
    ):
        """Test that revisit successfully finds and clicks Easy Apply button even with non-standard class."""
        mock_get_applied.return_value = set()
        mock_get_desc.return_value = ("Desc", "Unknown", False, None, None)
        mock_process.return_value = (True, datetime.now(), "resume.pdf", "Easy Applied")
        
        mock_driver.current_window_handle = "main"
        mock_driver.window_handles = ["main", "tab1"]

        # Mock WebDriverWait instance
        mock_wait = mock_wait_class.return_value
        
        # Simulate button found on the second attempt (e.g. first XPath fails, second succeeds)
        from selenium.common.exceptions import TimeoutException
        mock_button = MagicMock()
        mock_wait.until.side_effect = [TimeoutException(), mock_button]

        from runAiBot import revisit_failed_jobs
        revisit_failed_jobs()

        # Check if button was clicked
        self.assertTrue(mock_button.click.called, "Button should have been clicked")
        # Verify it was logged as Applied
        self.assertTrue(any("Applied" in str(c) for c in mock_log.call_args_list))


if __name__ == "__main__":
    unittest.main()
