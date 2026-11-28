# Final Assessment

## A. Self-assessment against typical capstone criteria
Scale: 4 = exceeds, 3 = meets, 2 = partial, 1 = missing. Evidence is a file you can open.

| Criterion | Score | Evidence | Gap / next step |
|---|---|---|---|
| Project definition and planning | 4 | `SPECIFICATION.md` (IDs + acceptance criteria), `PROJECT_PLAN.md` | |
| Implementation quality | 3 | Layered code, 99% coverage, additive schema | No auth |
| Application of earlier skills | 4 | Skills matrix in `CAPSTONE_REPORT.md` s6 | |
| Testing and debugging | 4 | 93 tests + 13 E2E; 6 documented bugs with regression tests + 3 tooling errors caught | Branch coverage, load test |
| Optimisation | 3 | `perf_capstone.json`: 28 ms -> 0.2 ms; streaming | Unpaged search is O(n) |
| Security | 3 | Injection/XSS tests, headers, non-root | No auth, no rate limiting inside Flask |
| Deployment and operations | 2 | Complete pipeline, rehearsal log | **Not yet run on a real server** |
| Documentation | 4 | User, maintenance, deployment, runbook, report | |
| Presentation | 3 | Deck + script + Q&A prep | Needs live rehearsal |

Items scored 2-3 are stated plainly because an assessor will find them anyway; naming them first builds credibility.

## B. Mentor / stakeholder feedback (to be completed by reviewers)
| Reviewer | Role | Date | Strengths noted | Improvements suggested | Score /10 |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |

### Suggested review questions
1. Can you run the app from the README alone in under 5 minutes?
2. Does the budget feature behave as you expect at the 80% and 100% boundaries?
3. Which part of the code would be hardest to change safely, and why?
4. Is the evidence (tests, benchmarks, screenshots) convincing for each claim made?
5. What should be the next feature, and is the design ready for it?

## C. Action plan after feedback
| Feedback | Action | Owner | Due |
|---|---|---|---|
| | | | |
