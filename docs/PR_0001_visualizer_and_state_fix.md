PR: Visualizer PNG fallback + arousal accumulation fix

Summary:
- Improve `scripts/visualize/aggregate_metrics.py` to show clearer messages when optional dependencies (plotly/pandas) are missing and write a static HTML fallback that embeds generated PNG plots and the summary text.
- Fix internal_state arousal accumulation: previously a stimulus from "Воспитатель говорит:" was applied before decay which, when repeated each step, caused a monotonic increase in `arousal` (and therefore `temperature`). The change defers applying the small arousal boost until after decay and caps automatic boosts when arousal is already moderately high.

Files changed:
- scripts/visualize/aggregate_metrics.py: added user-facing messages about optional deps and a static HTML fallback referencing PNG plots and summary.
- src/core/core.py: replaced immediate arousal increment with a stimulus flag; apply increment after decay with cap (no boost if arousal >= 0.6).

Reasoning:
- Applying decay before stimulus avoids multiplicative drift under repeated small stimuli.
- The visualizer fallback ensures users get useful output even without heavy optional packages.

Tests and smoke:
- Added unit test `tests/test_metrics_io.py` earlier; ran it (OK).
- Ran visualizer tests (scripts.visualize.test_aggregate_metrics) — OK.
- Ran smoke: scripts/dynamic_test.py then aggregate_metrics.main() — completed; PNGs and static HTML fallback written when plotly unavailable.

Notes:
- Did not remove or change any todo entries; updated statuses accordingly.
- Optional dependency installation: `pip install plotly pandas matplotlib` to get full interactive plots.
