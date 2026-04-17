import csv
import datetime
from collections import defaultdict
import os


def sync_log():
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(base_path, 'data', 'excels', 'all_applied_applications_history.csv')
    log_path = os.path.join(base_path, 'logs', 'job_application_log.md')

    if not os.path.exists(csv_path):
        print("CSV not found")
        return

    data = []
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                raw_date = row.get('Date Applied', '')
                try:
                    dt = datetime.datetime.strptime(raw_date, '%Y-%m-%d %H:%M:%S.%f')
                except ValueError:
                    dt = datetime.datetime.strptime(raw_date, '%Y-%m-%d %H:%M:%S')

                ds = dt.strftime('%Y-%m-%d')
                ts = dt.strftime('%Y-%m-%d %H:%M:%S')
                data.append({
                    'company': row.get('Company', 'Unknown'),
                    'description': row.get('Title', 'No Role Specified'),
                    'skills': row.get('Skills required', 'N/A'),
                    'date': dt,
                    'timestamp': ts,
                    'link': row.get('Job Link', '#'),
                    'date_str': ds
                })
            except Exception:
                continue

    data.sort(key=lambda x: x['date'], reverse=True)

    limit = 100
    recent_data = data[:limit]

    grouped = defaultdict(list)
    for e in recent_data:
        grouped[e['date_str']].append(e)

    sorted_dates = sorted(grouped.keys(), reverse=True)

    recovery_tail = ""
    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            existing_log = f.read()
        marker = "\n### Revisit:"
        marker_index = existing_log.find(marker)
        if marker_index != -1:
            recovery_tail = existing_log[marker_index:]

    content = "# 📊 LinkedIn Job Application Executive Log\n\n"
    content += f"*Last Updated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n"
    content += "### 📈 Career Momentum Summary\n"
    content += f"- **Total Applications Tracked**: {len(data)}\n"
    content += f"- **Target Roles**: GenAI Architect, Agentic AI Architect\n\n"
    content += "---\n\n"

    for d in sorted_dates:
        entries = grouped[d]
        content += f"## 📅 {d}\n"
        content += f"**Applications**: {len(entries)}\n\n"
        content += "| Time | Company | Role/Description | Skills | Link |\n"
        content += "| :--- | :--- | :--- | :--- | :--- |\n"
        for e in entries:
            time_only = e['timestamp'].split(' ')[1]
            link_md = f"[View Listing]({e['link']})" if e['link'].startswith('http') else "N/A"
            content += f"| {time_only} | **{e['company']}** | {e['description']} | {e['skills']} | {link_md} |\n"

        content += "\n---\n\n"

    if recovery_tail:
        content += "## Recovery Log\n\n"
        content += recovery_tail.lstrip("\n")

    with open(log_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Successfully synced {len(recent_data)} records to {log_path}")


if __name__ == "__main__":
    sync_log()
