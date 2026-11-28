import re
from pathlib import Path

template = Path("app/infrastructure/pdf/templates/general_report_model.html").read_text(encoding="utf-8")

sheets = re.findall(r'<div class="sheet-content" id="([^"]+)">([\s\S]*?)(?=<div class="sheet-content"|$)', template)
print(f"Total sheets found: {len(sheets)}")

for sid, content in sheets:
    title_match = re.search(r'<h3[^>]*>(.*?)</h3>', content)
    title = re.sub(r'<[^>]+>', '', title_match.group(1)).strip() if title_match else "Sem título"
    # Find placeholders or tables
    placeholders = re.findall(r'\{\{([^\}]+)\}\}', content)
    empty_cells = len(re.findall(r'<td>\s*(?:—|-|N/A|)\s*</td>', content))
    print(f"\nSheet [{sid}]: {title}")
    print(f"  Length: {len(content)} chars")
    print(f"  Placeholders: {placeholders[:5]}... (Total: {len(placeholders)})")
