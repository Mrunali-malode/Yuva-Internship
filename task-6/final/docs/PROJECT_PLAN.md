# Project Plan

## Work breakdown across the internship (how each task fed the capstone)
| Phase | Task | Output that the capstone reuses |
|---|---|---|
| 1 | Requirements and design | Architecture, API shape, data model |
| 2 | Implementation | Flask app, SQLite, validators, SPA |
| 3 | Debugging and review | Bug log, code review; BUG-01..03 fixed |
| 4 | Testing | Unit / integration / edge / system tests, benchmark |
| 5 | Deployment | Docker, nginx, CI/CD, monitoring, backups, rollback |
| **6** | **Capstone** | Spec -> features -> tests -> optimisation -> docs -> presentation |

## Capstone timeline (effort estimate, adjust dates to your calendar)
| Step | Deliverable | Done when | Status |
|---|---|---|---|
| 1. Plan | `SPECIFICATION.md`, this plan | Every feature has acceptance criteria | Done |
| 2. Backend | Budgets, export, search + validators | Endpoints return correct data | Done |
| 3. Tests first-pass | `test_capstone.py` (23 tests) | Found CAP-BUG-01 | Done |
| 4. Frontend | Edit, budgets panel, search, export, dark/mobile | Browser E2E green | Done |
| 5. Debug | Fixed CAP-BUG-01..03 (see `DEBUGGING_LOG.md`) | Zero failing tests | Done |
| 6. Optimise | Covering index, streaming export, benchmark | Targets in spec met | Done |
| 7. Harden | Coverage 99%, production tests, smoke test extended | Gaps closed | Done |
| 8. Document | User guide, maintenance guide, report | A newcomer can run and extend it | Done |
| 9. Present | Deck, script, demo, Q&A prep | Rehearsed under 7 minutes | **Yours to rehearse** |
| 10. Deploy for real | Follow `DEPLOYMENT.md` on a server | Live URL, smoke test passes | **Yours (needs your server/account)** |
| 11. Assess | Mentor feedback in `ASSESSMENT.md` | Feedback recorded | **Yours** |

## Resources
Python 3.12, Flask, SQLite, vanilla JS, unittest, Playwright (optional), Docker, GitHub Actions, a small Linux VM.
All free or free-tier. No paid services required.

## Definition of done
Every spec criterion has a passing automated test; docs let a newcomer run, deploy, and extend the app;
the presentation tells the story with a live demo and honest limitations.
