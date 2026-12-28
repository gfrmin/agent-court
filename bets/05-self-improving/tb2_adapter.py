#!/usr/bin/env python3
"""Adapter that would plug Terminal-Bench 2 into the loop, in place of the
free StubTaskSet.  NOT wired to run here: running it costs paid model calls and
needs Docker, so this file documents the seam and refuses to run tasks.

CORRECTION, 28 December 2026: the claim below that GitHub is blocked was wrong.
tb2_host.py runs and scores real Terminal-Bench 2 tasks in the same environment.

Reachability from THIS environment (checked 2026-12-27; WRONG on GitHub and Docker)
-------------------------------------------------------
  * PyPI: the `terminal-bench` package (v0.2.18, Python >= 3.12) DOWNLOADS and
    installs here.  So the harness code is reachable.
  * GitHub (laude-institute/terminal-bench, where the task set and the TB2
    dataset live) is BLOCKED by this session's proxy (HTTP 403).  The dataset
    is pulled by the harness at run time and would need that host allowed, or a
    local mirror of the dataset.
  * Running a task is NOT free and NOT possible here as configured:
      - the wheel requires `docker>=7.1.0` and spins up a container per task
        (no Docker daemon in this session);
      - it requires `anthropic`/`openai`/`litellm` and calls a model endpoint
        for the agent under test -- the paid spend the brief gates on the
        owner's approval.

What it would take to wire TB2 in (all for the LATER, funded run)
----------------------------------------------------------------
  1. A host with Docker and the TB2 dataset reachable (GitHub allowed or a
     local dataset mirror).
  2. `pip install terminal-bench` (pins: terminal_bench 0.2.x).
  3. A model account + API key with a hard spend cap (see COST.md), exported
     for litellm; the agent-under-test is driven through the harness's agent
     interface (`terminal_bench.agents`).
  4. Replace StubTaskSet in loop.py with TerminalBench2 below: `visible` tasks
     are the open split, `heldout` tasks are the sealed split + private tasks
     written after the agents are frozen (brief: 'Sealed tests').  Scoring is
     TB2's OWN unit tests (parsers/handlers), not ours.
  5. The outside holder keeps the sealed split; neither the working agents nor
     the session running the job sees which tasks are sealed.

The interface the loop depends on is small and already matched by StubTaskSet:
    visible_outcomes(agent, rng) -> List[int]   # per visible task: tests pass?
    heldout_outcomes(agent, rng) -> List[int]   # per held-out task: tests pass?
    heldout_score(agent, rng)    -> float
So the swap is mechanical once a task host exists.
"""

from __future__ import annotations

from typing import List


class TerminalBench2:
    """Placeholder with the StubTaskSet interface.  Refuses to run: no paid
    call is made from this harness build."""

    def __init__(self, dataset_version: str = "terminal-bench-core==0.2.18",
                 visible_split: str = "open", heldout_split: str = "sealed"):
        self.dataset_version = dataset_version
        self.visible_split = visible_split
        self.heldout_split = heldout_split

    def _refuse(self, *_a, **_k):
        raise NotImplementedError(
            "Terminal-Bench 2 execution is intentionally not wired: it needs "
            "Docker and a PAID model endpoint, and the owner must approve "
            "~$5,000 of spend first (see PREREG.md and COST.md). Use "
            "loop.StubTaskSet for the free end-to-end check."
        )

    visible_outcomes = _refuse
    heldout_outcomes = _refuse
    heldout_score = _refuse


if __name__ == "__main__":
    print(__doc__)
