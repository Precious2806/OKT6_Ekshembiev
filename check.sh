set -o pipefail

title=$1
shift
printf '## %s\n\n```text\n$ %s\n' "$title" "$*" >> report.md
"$@" 2>&1 | tee -a report.md
status=$?
printf '```\n\nКод возврата `%s`\n\n' "$status" >> report.md
exit "$status"
