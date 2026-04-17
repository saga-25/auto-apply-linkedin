import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))
import re
from datetime import datetime
from collections import defaultdict


def log_application_to_markdown(
    company_name: str,
    job_description: str,
    application_date: datetime,
    application_link: str,
    skills: str = "",
) -> None:
    """
    Logs job application details to a markdown file with date-based headers.
    Maintains reverse-chronological order with most recent entries at the top.

    Args:
        company_name: Name of the company where application was submitted
        job_description: Description of the job applied for
        application_date: Date and time when application was submitted
        application_link: Link to the job application or job posting
        skills: Skills required for the job
    """
    try:
        # Define log file path
        log_file_path = os.path.join(
            os.path.dirname(__file__), "job_application_log.md"
        )

        # Format date for header and entry
        actual_date = application_date if isinstance(application_date, datetime) else datetime.now()
        
        date_str = actual_date.strftime("%Y-%m-%d")
        timestamp = actual_date.strftime("%Y-%m-%d %H:%M:%S")

        # Format job description (truncate if too long and clean up)
        cleaned_description = re.sub(r"\s+", " ", str(job_description).strip())
        if len(cleaned_description) > 200:
            cleaned_description = cleaned_description[:200] + "..."

        # Create new entry
        new_entry = {
            "company": company_name,
            "description": cleaned_description,
            "skills": str(skills).strip() if skills else "N/A",
            "date": actual_date,
            "timestamp": timestamp,
            "link": application_link,
            "date_str": date_str,
        }

        # Read existing content if file exists
        existing_entries = []
        if os.path.exists(log_file_path):
            with open(log_file_path, "r", encoding="utf-8") as f:
                content = f.read()

            # Parse existing entries using regex (more robust)
            entry_pattern = r"- \*\*Company\*\*: (.*?)\n\s+- \*\*Job Description\*\*: (.*?)\n\s+- \*\*Application Date\*\*: (.*?)\n\s+- \*\*Application Link\*\*: (.*?)\n"
            # Improved table pattern to handle both markdown links and plain text (like "Easy Applied")
            table_pattern = r"\| (.*?) \| \*\*(.*?)\*\* \| (.*?) \| (.*?) \| (.*?) \|"
            
            # First try new table format
            for match in re.finditer(table_pattern, content):
                time_str, company, desc, skills_match, link_col = match.groups()
                
                # Clean up and skip header/separator
                time_str = time_str.strip()
                if time_str in ["Time", ":---"] or not time_str:
                    continue
                    
                # Extract link if in markdown format [text](link), otherwise use as is
                link_match = re.search(r"\[.*?\]\((.*?)\)", link_col)
                link = link_match.group(1) if link_match else link_col.strip()

                header_match = list(re.finditer(r"## 📅 (.*?)(\n|$)", content[:match.start()]))
                if header_match:
                    ds = header_match[-1].group(1).strip()
                    ts = f"{ds} {time_str}"
                    try:
                        dt = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
                        existing_entries.append({
                            "company": company.strip(),
                            "description": desc.strip(),
                            "skills": skills_match.strip() if skills_match else "N/A",
                            "date": dt,
                            "timestamp": ts,
                            "link": link,
                            "date_str": ds,
                        })
                    except ValueError:
                        pass
            
            # Also try old format for backward compatibility
            for match in re.finditer(entry_pattern, content):
                company, desc, ts, link = match.groups()
                try:
                    dt = datetime.strptime(ts.strip(), "%Y-%m-%d %H:%M:%S")
                    ds = dt.strftime("%Y-%m-%d")
                    if not any(e["timestamp"] == ts.strip() and e["company"] == company.strip() for e in existing_entries):
                        existing_entries.append({
                            "company": company.strip(),
                            "description": desc.strip(),
                            "skills": "N/A",
                            "date": dt,
                            "timestamp": ts.strip(),
                            "link": link.strip(),
                            "date_str": ds,
                        })
                except ValueError:
                    pass

        # Add new entry
        existing_entries.append(new_entry)

        # Sort entries by date descending (most recent first)
        existing_entries.sort(key=lambda x: x["date"], reverse=True)

        # Group by date_str
        grouped = defaultdict(list)
        for entry in existing_entries:
            grouped[entry["date_str"]].append(entry)

        # Sort date groups by date descending
        sorted_dates = sorted(
            grouped.keys(), key=lambda d: datetime.strptime(d, "%Y-%m-%d"), reverse=True
        )

        # Build new content (Executive Style)
        new_content = "# 📊 LinkedIn Job Application Executive Log\n\n"
        new_content += f"*Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n"
        
        # Total stats
        total_apps = len(existing_entries)
        new_content += f"### 📈 Career Momentum Summary\n"
        new_content += f"- **Total Applications Tracked**: {total_apps}\n"
        new_content += f"- **Target Roles**: GenAI Architect, Agentic AI Architect\n\n"
        new_content += "---\n\n"

        for date in sorted_dates:
            day_entries = grouped[date]
            count = len(day_entries)
            new_content += f"## 📅 {date}\n"
            new_content += f"**Applications**: {count}\n\n"
            
            # Start table with Skills column
            new_content += "| Time | Company | Role/Description | Skills | Link |\n"
            new_content += "| :--- | :--- | :--- | :--- | :--- |\n"
            for entry in day_entries:
                time_only = entry["timestamp"].split(" ")[1] if " " in entry["timestamp"] else "N/A"
                link_text = "[View Listing]" if entry["link"].startswith("http") else entry["link"]
                if entry["link"].startswith("http"):
                    link_md = f"[{link_text}]({entry['link']})"
                else:
                    link_md = entry["link"]
                new_content += f"| {time_only} | **{entry['company']}** | {entry['description']} | {entry.get('skills', 'N/A')} | {link_md} |\n"
            new_content += "\n---\n\n"

        # Write back to file
        with open(log_file_path, "w", encoding="utf-8") as f:
            f.write(new_content)

    except Exception as e:
        print(f"Failed to log application to markdown: {str(e)}")



# Unit Test
def test_log_application_to_markdown():
    # Test 1: Add first entry
    dt1 = datetime(2026, 4, 8, 10, 0, 0)
    log_application_to_markdown("Company A", "Description A", dt1, "http://link1")

    with open("job_application_log.md", "r", encoding="utf-8") as f:
        content = f.read()
    assert "## 📅 2026-04-08" in content
    assert "Company A" in content
    assert "Description A" in content
    assert "10:00:00" in content
    print("Test 1 passed: First entry added")


    # Test 2: Add second entry on same date
    dt2 = datetime(2026, 4, 8, 11, 0, 0)
    log_application_to_markdown("Company B", "Description B", dt2, "http://link2")

    with open("job_application_log.md", "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")
    # Check order: Company B should be before Company A since newer
    b_index = next(i for i, line in enumerate(lines) if "Company B" in line)
    a_index = next(i for i, line in enumerate(lines) if "Company A" in line)
    assert b_index < a_index, "Newer entry should be before older on same date"
    print("Test 2 passed: Second entry added, order correct")

    # Test 3: Add entry on different date (older)
    dt3 = datetime(2026, 4, 7, 12, 0, 0)
    log_application_to_markdown("Company C", "Description C", dt3, "http://link3")

    with open("job_application_log.md", "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")
    # Check date order: 2026-04-08 before 2026-04-07
    date8_index = next(i for i, line in enumerate(lines) if "## 📅 2026-04-08" in line)
    date7_index = next(i for i, line in enumerate(lines) if "## 📅 2026-04-07" in line)
    assert date8_index < date7_index, "Newer date should be before older date"

    print("Test 3 passed: Older date added, overall order correct")

    # Test 4: Truncation
    long_desc = "A" * 300
    dt4 = datetime(2026, 4, 9, 13, 0, 0)
    log_application_to_markdown("Company D", long_desc, dt4, "http://link4")

    with open("job_application_log.md", "r", encoding="utf-8") as f:
        content = f.read()
    assert "..." in content
    assert "Company D" in content
    # Check that the description is in a table row
    assert "| Company D" in content or "**Company D**" in content
    print("Test 4 passed: Description truncated and entry added")


    print("All unit tests passed!")


if __name__ == "__main__":
    test_log_application_to_markdown()
