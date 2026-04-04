COMMIT_PROMPT = """\
=== COMMIT ===

Task: {task_title}
Files to Commit: {file_list}
Review Status: {review_status}
QA Status: {qa_status}

GATE CHECK:
- Review must be PASS: {review_pass}
- QA must be PASS: {qa_pass}

Commit Message Format:
  feat: {commit_subject}

  {commit_body}

Only commit if BOTH gates are PASS.
"""
