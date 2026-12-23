# FORGE AI agent (FastAPI, private)
Takes a submitted version from Django, reads its documents and public GitHub repository as **data**,
asks the configured model to score the rubric with evidence, and returns a signed report. A score without
evidence is withheld for human review. Submitted code is never run or installed.

Django calculates the official score (20% AI, 80% human) and a person approves it.

    pip install -r requirements/development.txt
    pytest

Needs `AI_AGENT_SERVICE_TOKEN`, `AI_AGENT_BACKEND_URL`, `AI_AGENT_PROVIDER` (`anthropic` or
`openai_compatible`), `AI_AGENT_API_KEY`, `AI_AGENT_MODEL`. Without a key and model it refuses jobs with
`provider_not_configured`. Never publish its port.
