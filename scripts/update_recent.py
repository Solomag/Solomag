"""Fill the README's recent-contributions block with the latest merged PRs to other people's repos."""
import json
import pathlib
import re
import subprocess

USER = "Solomag"
LIMIT = 6
README = pathlib.Path(__file__).resolve().parent.parent / "README.md"

out = subprocess.run(
    ["gh", "api", "-X", "GET", "search/issues",
     "-f", f"q=author:{USER} is:pr is:merged is:public -user:{USER}",
     "-f", "sort=updated", "-f", "per_page=30"],
    capture_output=True, text=True, encoding="utf-8", check=True).stdout
items = json.loads(out)["items"]
items.sort(key=lambda i: i["pull_request"]["merged_at"], reverse=True)

lines = []
for i in items[:LIMIT]:
    repo = i["repository_url"].split("/repos/")[1]
    date = i["pull_request"]["merged_at"][:10]
    title = i["title"].replace("|", "\\|")
    lines.append(f"- [{title}]({i['html_url']}) — **{repo.split('/')[1]}** · {date}")

text = README.read_text(encoding="utf-8")
new = re.sub(r"(<!-- recent:start -->\n).*?(<!-- recent:end -->)",
             lambda m: m.group(1) + "\n".join(lines) + "\n" + m.group(2),
             text, flags=re.S)
README.write_text(new, encoding="utf-8")
