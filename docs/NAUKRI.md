# Naukri adapter

Adds Naukri support alongside the LinkedIn bot, reusing `src/config/search.py`
(search terms, location, bad words).

## Run
```
python src/runNaukriBot.py
```

## Configure (`src/config/naukri.py`)
- `naukri_dry_run` (default `True`): search and list matches, never apply.
- `naukri_pause_before_submit` (default `True`): confirm each application.
- `naukri_max_applies_per_run`: cap per run.
- `naukri_screening_answers`: answers for common screening questions
  (notice period, CTC, experience, location...). Unanswered questions pause
  for manual input instead of guessing.

## Login
Credentials are never stored in config. Either set environment variables
`NAUKRI_USERNAME` / `NAUKRI_PASSWORD`, or leave them unset and log in manually
when the browser pauses.

## Notes
- Naukri actively detects automation; keep volumes low and review enabled.
- Selectors target the current `srp-jobtuple-wrapper` cards with a fallback
  for legacy `jobTuple` markup; if Naukri changes its DOM, update
  `src/modules/naukri.py` and `tests/test_naukri_adapter.py`.
