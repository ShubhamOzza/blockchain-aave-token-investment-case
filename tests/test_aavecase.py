import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from aavecase import measures as M

ROOT = Path(__file__).resolve().parents[1]


def series(vals):
    return pd.Series(vals, index=pd.date_range("2026-01-01", periods=len(vals), freq="D"))


def test_metrics_on_a_known_path():
    m = M.metrics(series([100, 110, 99, 120]), rf=0.0, days_per_year=365)
    assert abs(m["total"] - 0.2) < 1e-12
    assert abs(m["mdd"] - (99 / 110 - 1)) < 1e-12


def test_negative_sharpe_rewards_volatility():
    """The brief's warning: with a negative excess return, more volatility pulls Sharpe toward zero."""
    calm = M.metrics(series([100, 99, 98, 97, 96, 95, 94]), 0.04, 365)
    wild = M.metrics(series([100, 80, 110, 70, 105, 75, 94]), 0.04, 365)
    assert calm["total"] == wild["total"] and wild["sharpe"] > calm["sharpe"]


def test_beta_of_scaled_series():
    rng = np.random.default_rng(0)
    b = pd.Series(rng.normal(0, 0.02, 400))
    assert abs(M.beta(1.5 * b, b) - 1.5) < 1e-12
    draws = M.bootstrap_beta(1.5 * b, b, 50, 1, block=7)
    assert np.allclose(draws, 1.5)


def test_half_unit_rule():
    assert M.verdict("92.08", 92.084) == "matches" and M.verdict("92.08", 92.09) == "differs"
    assert M.verdict("-47", -46.6) == "matches"


def test_results_have_every_deck_number():
    res = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))
    tgt = json.loads((ROOT / "paper" / "targets.json").read_text(encoding="utf-8"))
    assert set(res["verdicts"]) == {c["id"] for c in tgt["claims"]}


def test_documents_are_current():
    for tool in ("render.py", "make_notebook.py"):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / tool), "--check"], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
