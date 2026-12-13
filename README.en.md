# Commute & School District

GIS rules plus model explanation: score each candidate school by network distance, travel mode,
catchment, enrolment warning and residence years, then let the runtime model explain the scoring,
the commute plan and the items still to verify.

## Stage

Stage B. The program owns every recomputable fact (distance, minutes, four weighted scores,
eligibility, level, verification items); the runtime model writes explanations, verification steps
and per-candidate notes; 20 gates must pass before a card can be confirmed.

## Core model task

> Propose candidate routes and open verification items from network and catchment facts.

Artifact: **commute-school comparison card** (8 sections, Markdown and HTML card).

## How the hard facts are computed

- Minutes = distance / mode speed x 60 + fixed overhead (bus wait 6, bike pickup 2, parking 3)
  + 4 minutes per transfer.
- Only modes enabled by the household (`allowed_modes`) can win the shortest route; other routes
  are still listed and marked unused.
- Scores: commute 40, catchment 30 (in 30 / shared 18 / out 6), eligibility 20 (green 20 / yellow
  12 / red 4, zero when residence years fall short), access 10 (0 transfers 10 / 1 transfer 6 /
  2+ transfers 2).
- A school is reportable only when residence years are met and it is not out of catchment; the
  primary school is the best-scoring reportable one, never the best-scoring ineligible one.
- Five verification kinds: commute over tolerance (blocking), uncertain catchment (blocking),
  enrolment risk (blocking), transfer needed (reminder), arrival buffer under 5 minutes (reminder).
- Level: A >= 80 with no blocking item, B >= 65, otherwise C; no reportable school forces C.

## Quick start

```bash
python -m venv .venv
. .venv/bin/activate
pip install -e ".[dev]"
python -m commute_school intake --input examples/commute-school-case.json --out draft.json
export COMMUTE_SCHOOL_MODEL_BASE_URL=https://api.example.invalid/v1
export COMMUTE_SCHOOL_MODEL_API_KEY=...
export COMMUTE_SCHOOL_MODEL_NAME=...
python -m commute_school run --input examples/commute-school-case.json
uvicorn commute_school.iface.web:app --reload
```

Exit codes: 2 invalid input, 3 model not configured, 4 gate failure or tamper, 5 model call failed.

## Sample

`examples/commute-school-case.json` is synthetic: a 2027 household compares three schools where the
two highest scores are not reportable, so the primary must fall back to the only eligible school.

## Boundaries

- Python 3.10+, dependencies in `pyproject.toml`.
- No real keys in the repo; `.env.example` lists names only, all prefixed `COMMUTE_SCHOOL_`.
- Synthetic OpenAI-compatible endpoint only; distances and catchments are fictional.

## Author

Anastasia Wells · GitHub @wushiyi105-jpg · VictoriaParrett@outlook.com
