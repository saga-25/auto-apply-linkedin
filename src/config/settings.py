import os
# >>>>>>>>>>> LinkedIn Settings <<<<<<<<<<<


close_tabs = False
follow_companies = False

## Upcoming features (In Development)
# # Send connection requests to HR's
# connect_hr = True                  # True or False, Note: True or False are case-sensitive

# # What message do you want to send during connection request? (Max. 200 Characters)
# connect_request_message = ""       # Leave Empty to send connection request without personalized invitation (recommended to leave it empty, since you only get 10 per month without LinkedIn Premium*)

run_non_stop = False
alternate_sortby = True
cycle_date_posted = True
stop_date_cycle_at_24hr = True


generated_resume_path = "data/resumes/"


# Application Settings
file_name = "data/excels/all_applied_applications_history.csv"
failed_file_name = "data/excels/all_failed_applications_history.csv"
skipped_file_name = "data/excels/all_skipped_applications_history.csv"
logs_folder_path = "logs/"

# Revisit failed jobs toggle
revisit_failed_jobs_enabled = False  # Set to True to enable revisiting failed job applications

click_gap = 1
run_in_background = os.getenv("RUN_IN_BACKGROUND", "False").lower() == "true"

disable_extensions = False
safe_mode = True
smooth_scroll = False
keep_screen_awake = True
stealth_mode = False
showAiErrorAlerts = False

# Use ChatGPT for resume building (Experimental Feature can break the application. Recommended to leave it as False)
# use_resume_generator = False       # True or False, Note: True or False are case-sensitive ,   This feature may only work with 'stealth_mode = True'. As ChatGPT website is hosted by CloudFlare which is protected by Anti-bot protections!
