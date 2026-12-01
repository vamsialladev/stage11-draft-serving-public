"""Arm A: the hosted API path as it is today. Stage 9's arm C (S9-C), unchanged, through its app runtime (D-005).

Nothing here changes Stage 9's behaviour: the prompt (`config/prompts/arm_c_v1.md`), tools, loop, validation,
limits and model come from the pinned clone (D-001). The model is the one the app's settings name
(`ANTHROPIC_MODEL`), checked against Stage 9's allowed list. Its freeze is `arms/a_api/freeze.json`.
"""

ARM = "A"
NAME = "a_api"
DESCRIPTION = "hosted API, as is: Stage 9's app path (rules engine, tool loop, validation), circuit breaker on"
