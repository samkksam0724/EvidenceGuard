import subprocess
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from modules.reliability import STATUS_CONFLICTING, STATUS_SUPPORTED

ORIGINAL = BASE_DIR / "data" / "synthetic_eval"
DEGRADED = BASE_DIR / "data" / "synthetic_eval_degraded"

ORDER = [
    "original",
    "blur_light", "blur_medium", "blur_heavy",
    "noise_light", "noise_medium", "noise_heavy",
    "rotate_light", "rotate_medium", "rotate_heavy",
]


def folder_for(name):
    return ORIGINAL if name == "original" else DEGRADED / name


def run_one(name):
    print(f"Running {name} ...", flush=True)
    result = subprocess.run(
        [sys.executable, str(BASE_DIR / "evaluation" / "run_evaluation.py"),
         str(folder_for(name))],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(result.stderr[-500:])


def summarise(name):
    path = folder_for(name) / "results.csv"
    if not path.exists():
        return None

    df = pd.read_csv(path)
    clean = df[df["error_type"] == "clean"]
    errors = df[df["error_type"] != "clean"]

    handled = [STATUS_SUPPORTED, STATUS_CONFLICTING, "ERROR"]
    unexpected_abstain = df[
        ~df["predicted_status"].isin(handled)
        & (df["predicted_status"] != df["expected_status"])
    ]

    return {
        "condition": name,
        "correct": int(df["correct"].sum()),
        "total": len(df),
        "false_alarms": int((clean["predicted_status"] == STATUS_CONFLICTING).sum()),
        "missed_errors": int((errors["predicted_status"] == STATUS_SUPPORTED).sum()),
        "unexpected_abstentions": len(unexpected_abstain),
        "crashed": int((df["predicted_status"] == "ERROR").sum()),
    }


def main():
    names = sys.argv[1:] or ORDER

    for name in names:
        run_one(name)

    rows = [summarise(n) for n in ORDER]
    rows = [r for r in rows if r]
    table = pd.DataFrame(rows)

    DEGRADED.mkdir(parents=True, exist_ok=True)
    table.to_csv(DEGRADED / "summary.csv", index=False)

    print("\n" + table.to_string(index=False))
    print(f"\nSaved {DEGRADED / 'summary.csv'}")

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is not installed, so no graph was drawn.")
        return

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(table["condition"], table["correct"])
    ax.set_ylabel("Projects handled correctly (out of 20)")
    ax.set_title("EvidenceGuard accuracy as scan quality drops")
    ax.set_ylim(0, 20)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig(DEGRADED / "accuracy_by_condition.png", dpi=150)
    print(f"Saved {DEGRADED / 'accuracy_by_condition.png'}")


if __name__ == "__main__":
    main()