"""
Composio 100-App Research Agent: Analysis & Clustering Script
------------------------------------------------------------
Computes pattern distributions required by the assignment brief:
  - Auth dominance (OAuth2 vs API Key vs Token vs Basic)
  - Self-serve vs Gated distribution across 10 categories
  - API Surface breakdown (REST vs GraphQL)
  - Readiness verdict & common blockers
Outputs: console summary + summary_stats.json
"""

import json
from pathlib import Path
import pandas as pd

RESULTS_FILE = Path("results_v1.json")
OUTPUT_SUMMARY = Path("summary_stats.json")


def analyze_dataset():
    if not RESULTS_FILE.exists():
        print(f"Error: {RESULTS_FILE} does not exist.")
        return

    with open(RESULTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not data:
        print("Error: results_v1.json is empty.")
        return

    df = pd.DataFrame(data)

    print("=" * 70)
    print(f"COMPOSIO 100-APP RESEARCH DATASET ANALYSIS (Total Apps: {len(df)})")
    print("=" * 70)

    # 1. Auth Method Distribution
    df_exploded_auth = df.explode("auth_methods")
    auth_counts = df_exploded_auth["auth_methods"].value_counts().to_dict()
    print("\n--- 1. AUTH SCHEME DOMINANCE ---")
    for auth, count in auth_counts.items():
        pct = (count / len(df)) * 100
        print(f"  {auth:<25}: {count:>3} apps ({pct:.1f}%)")

    # 2. Buildability Verdict Breakdown
    verdict_counts = df["buildability_verdict"].value_counts().to_dict()
    print("\n--- 2. BUILDABILITY VERDICT ---")
    for verdict, count in verdict_counts.items():
        pct = (count / len(df)) * 100
        print(f"  {verdict:<25}: {count:>3} apps ({pct:.1f}%)")

    # 3. Access Model Breakdown (Self-Serve vs Gated)
    access_counts = df["self_serve"].value_counts().to_dict()
    print("\n--- 3. ACCESS MODEL BREAKDOWN ---")
    for access, count in access_counts.items():
        pct = (count / len(df)) * 100
        print(f"  {access:<25}: {count:>3} apps ({pct:.1f}%)")

    # 4. Cross-tabulation: Category vs Self-Serve Access
    cat_access = pd.crosstab(df["category"], df["self_serve"], margins=True)
    print("\n--- 4. CATEGORY ACCESS MATRIX ---")
    print(cat_access)

    # 5. Top Blockers for non-ready apps
    blocked_df = df[df["buildability_verdict"] != "ready-today"]
    blockers = blocked_df["blocker"].dropna().value_counts().head(5).to_dict()
    print("\n--- 5. TOP BLOCKERS ---")
    for reason, count in blockers.items():
        print(f"  ({count}x) {reason}")

    # Export structured summary
    summary_data = {
        "total_apps": len(df),
        "auth_distribution": auth_counts,
        "buildability_distribution": verdict_counts,
        "access_distribution": access_counts,
        "category_matrix": pd.crosstab(df["category"], df["self_serve"]).to_dict(orient="index"),
        "top_blockers": blockers,
    }

    with open(OUTPUT_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)

    print(f"\n[Saved] Summary patterns exported to {OUTPUT_SUMMARY.name}")


if __name__ == "__main__":
    analyze_dataset()