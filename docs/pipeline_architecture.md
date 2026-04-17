# 🏗️ LinkedIn Auto-Applier: Pipeline Architecture

This document provides a conceptual overview and a visual mapping of the bot's execution pipeline. Understanding this flow is essential for maintaining the project and replicating this architecture in other automation or web-scraping agents.

## 🌉 Pipeline Flow Diagram (ASCII)

```mermaid
graph TD
    %% Orchestration Layer
    Entry[PowerShell: automated_run.ps1] -->|1. Setup Env| Env[Environment & Python Init]
    Env -->|2. Trigger Bot| Bot[runAiBot.py]

    %% Bot Initialization
    subgraph BotExecution [3. Bot Main Process]
        Start[Init WebDriver & Login] --> Recovery{Toggle: Revisit Failed Jobs?}
        Recovery -->|Enabled| Revisit[revisit_failed_jobs]
        Recovery -->|Disabled| Search[Search Loop: keywords/filters]
        Revisit --> Search
        
        subgraph JobProcessing [4. Job Processing Cycle]
            Card[Job Card Selection] --> Check[Parser: get_job_main_details]
            Check --> Filter[Blacklist & Already Applied?]
            Filter --> Desc[Desc Parser: AI Skills Extract]
            Desc --> Apply[Apply Logic: Easy vs External]
        end
        
        Search --> JobProcessing
        JobProcessing --> EndCycle[Summary Report]
    end

    %% Data Persistence & Logging
    Bot -->|5. Raw Data Dump| CSVs[(CSV History Files)]
    CSVs -->|Applied| AppCSV[all_applied_applications.csv]
    CSVs -->|Failed| FailCSV[all_failed_applications.csv]
    CSVs -->|Skipped| SkipCSV[all_skipped_applications.csv]

    %% Synchronization Layer
    Bot ---|6. Post-Run Sync| SyncScripts[Post-Processing Scripts]
    SyncScripts -->|Digest CSVs| MD_Logs[Markdown Dashboards]
    MD_Logs --> AppLog[job_application_log.md]
    MD_Logs --> SkipLog[jobs_skipped_log.md]
```

---

## 🧩 Core Architectural Concepts

### 1. The Orchestration Layer (`automated_run.ps1`)
**Concept**: Decouple the environment setup from the business logic.
By using a wrapper script (PowerShell/Bash), we ensure that the environment variables (like `RUN_IN_BACKGROUND`) and dependency paths are standardized before `python` is even called. It also allows sequential execution of separate tools (Bot -> Sync Loggers) without bloating the main Python code.

### 2. The Recovery Mechanism (`revisit_failed_jobs`)
**Concept**: Self-healing data state (Optional).
Automation is brittle due to network lag or UI changes. Instead of losing "Saved" or "Failed" jobs, the bot can read its own failure logs on startup and treat them as a priority queue. This behavior is controlled by the `revisit_failed_jobs_enabled` toggle in `config/settings.py` (disabled by default as per latest update). 
- **Replication Tip**: Always log "interrupted" or "uncertain" states to a separate file so they can be resumed later.

### 3. Strategy Pattern in Application (`Apply Logic`)
**Concept**: Handle diverse paths (Easy Apply vs. External) through a unified interface.
The bot determines the apply type dynamically and switches behavior. This allows the master loop to remain "clutter-free" while child functions handle the specific complexities of different web interactions.

### 4. Raw Data vs. UI Data (`CSV to Markdown`)
**Concept**: Separate "Persistence" from "Presentation".
- **Storage (CSVs)**: Append-only, raw, structural data used by the bot for decision making (e.g., "Have I applied to this ID before?").
- **Presentation (MD)**: Human-readable, grouped, and formatted logs.
By separating these, you can delete/change the UI presentation without losing the underlying history, or change the CSV structure without breaking the bot's logic.

### 5. Config-Driven Logic (`settings.py`)
**Concept**: Centralize variability.
Almost all behaviors (wait times, file names, AI providers) are externalized. This makes the bot "Environment Agnostic"—you can run it in a different folder or with different credentials by changing a single file.

---

## 🚀 How to Replicate
1. **Define your History**: Identify exactly what data bits you need (Job ID, Link, Reason).
2. **Build the "Checker"**: Create a function that determines if the current task was already completed by checking your history.
3. **Handle Errors via Logging**: Don't just `print(e)`; write the failure to a `failed.csv` so you can revisit it.
4. **Sync for Visibility**: Write a separate script that turns your messy CSVs into a beautiful Markdown report for the end-user.
