# bets

Work started from the page "A Court for Agents: big bets" (27 December 2026) at the owner's instruction. It is not part of the book or its papers: `tools/check_book.py` and `mdbook` do not read this folder. Each job has its own folder with code, a README and measured results. Private data (mail, ledgers of the owner's company) is never committed here.

- `01-read-thirty/`: read a few of a month's actions and state, at 95% confidence, a ceiling on the money that went wrong.
- `02-sealed-exam/`: SWE-bench Verified judged by a sealed referee that known cheats cannot pass; survived ~2,245 attacks with 0 getting through, and catches broken fixes the official leaderboard passes.
- `03-fail-together/`: how many agents fail the same job at once, forecast for systems and jobs never seen; and the finding that hard jobs explain almost all of it.
- `04-contract-court/`: a panel of AI judges that forecasts how a court will rule on a contract clause, tested on 20 real rulings issued after the models' training cut-off.
- `06-every-number/`: checks every number in a report against the sources it cites, with a script that verifies each quoted source word; measured on two real government reports.
- `09-trust-arena/`: a simulation of trust rules for an autonomous trading agent (ARIA Scaling Trust Arena), showing when the court's betting test beats simple rules and when it does not.
- `05-self-improving/`: which rule-sets let a self-improving agent get better while blocking cheats, on Terminal-Bench 2. A pilot ran (608 real task runs, $8.47): no rewrite beat the starting agent on the gate tasks, so it could not separate the gates. The full experiment is not run.
- `08-cannot-forge/`: a Lean proof that an accepted court log cannot be forged or rewritten (given sound crypto), and a Go checker ~110x faster than the Python one that agrees on every tested log.
- `07-attack-and-grants/`: seven attacks run against a private copy of the court through both the kernel and the judge (4 of 7 passed the full court), plus a Corrigibility Fund grant draft for the owner.
- `10-court-needed/`: a free simulation of when a self-improving agent needs an independent court: someone else must count every try, tasks and not attempts must be scored, and betting is worth its price only when the agent chooses when to stop.
