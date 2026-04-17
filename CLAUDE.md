# 🤖 LinkedIn Auto Job Applier Bot

## Project Overview
Automated LinkedIn job application bot that uses AI to answer application questions.

## Repository Structure
- `src/`: Core application logic
  - `config/`: Configuration files (Personal info, secrets, settings)
  - `modules/`: Helper modules (Selenium helpers, AI connectors)
  - `templates/`: HTML templates for the web dashboard
  - `app.py`: Flask web application for tracking
  - `runAiBot.py`: Main bot entry point
- `data/`: Data assets (CSV history, resumes)
- `logs/`: Application logs and screenshots
- `tests/`: Unit and integration tests
- `scripts/`: Utility scripts (log syncing)
- `docs/`: Project documentation

## Build & Run Commands
- **Install Dependencies**: `pip install -r requirements.txt`
- **Run Bot**: `python src/runAiBot.py`
- **Run Dashboard**: `python src/app.py`
- **Sync Logs**:
  - `python scripts/sync_markdown_log.py`
  - `python scripts/sync_skipped_log.py`

## Testing
- **Run all tests**: `python -m unittest discover tests`
- **Run specific test**: `python tests/test_revisit_simple.py`
- *Note: Tests automatically add `src/` to `sys.path`.*

## Guidelines
- Follow the modular structure: Logic in `modules/`, config in `config/`.
- Maintain path-agnostic code using `os.path` relative to `__file__`.
- Do not commit sensitive files listed in `.gitignore`.
- Every production fix should have a corresponding test in `tests/`.
