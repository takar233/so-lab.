#!/usr/bin/env python3
"""Аналіз CSV, створених repo_metrics.py. Запуск: python analysis.py"""
from pathlib import Path
import json
import math
import pandas as pd
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = HERE / "analysis_output"
OUT.mkdir(exist_ok=True)

required = ["commits.csv", "tags.csv", "ownership.csv", "evidence.csv", "release_size.csv", "sample30.csv"]
missing = [name for name in required if not (HERE / name).exists()]
if missing:
    raise SystemExit("Спочатку виконай python repo_metrics.py repo. Немає: " + ", ".join(missing))

commits = pd.read_csv(HERE / "commits.csv")
tags = pd.read_csv(HERE / "tags.csv")
ownership = pd.read_csv(HERE / "ownership.csv")
evidence = pd.read_csv(HERE / "evidence.csv")
sample = pd.read_csv(HERE / "sample30.csv")

commits["date"] = pd.to_datetime(commits["date"], utc=True, errors="coerce")
tags["date"] = pd.to_datetime(tags["date"], utc=True, errors="coerce")
commits["year"] = commits["date"].dt.year
real = commits[commits["is_bot"] == False].copy()  # noqa: E712

def savefig(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=160)
    plt.close()

# R2: частка SemVer і переходи між послідовними stable tags.
sem = tags[tags["is_semver"] == True].copy()  # noqa: E712
sem = sem[sem["prerelease"].isna() | (sem["prerelease"].astype(str) == "")]
sem = sem.sort_values("date")
transition_counts = {"major": 0, "minor": 0, "patch": 0, "other": 0}
gaps = []
prev = None
for _, row in sem.iterrows():
    if prev is not None:
        a = (int(prev["major"]), int(prev["minor"]), int(prev["patch"]))
        b = (int(row["major"]), int(row["minor"]), int(row["patch"]))
        if b[0] > a[0]:
            transition_counts["major"] += 1
        elif b[1] > a[1]:
            transition_counts["minor"] += 1
        elif b[2] > a[2]:
            transition_counts["patch"] += 1
        else:
            transition_counts["other"] += 1
        gaps.append((row["date"] - prev["date"]).total_seconds() / 86400)
    prev = row

# R3: commits per year and release tree size.
yearly = real.groupby("year").size().dropna()
if not yearly.empty:
    plt.figure(figsize=(9, 4))
    yearly.plot(kind="bar")
    plt.title("Коміти за роками (без ботів)")
    plt.xlabel("Рік"); plt.ylabel("Кількість комітів")
    savefig("commits_by_year.png")

if not tags.empty:
    release = tags.sort_values("date").copy()
    plt.figure(figsize=(10, 4))
    plt.plot(release["date"], release["tracked_files"], marker=".")
    plt.title("Кількість файлів у дереві релізів")
    plt.xlabel("Дата тегу"); plt.ylabel("Файли")
    savefig("release_file_count.png")
    plt.figure(figsize=(10, 4))
    plt.plot(release["date"], release["tree_bytes"] / (1024 * 1024), marker=".")
    plt.title("Розмір дерева релізів")
    plt.xlabel("Дата тегу"); plt.ylabel("МіБ")
    savefig("release_tree_size.png")

# R4: частка топ-3 учасників і bus factor за часткою commit-file ownership.
author_totals = real.groupby("author_id").size().sort_values(ascending=False)
total_author_commits = int(author_totals.sum())
top3_share = float(author_totals.head(3).sum() / total_author_commits) if total_author_commits else 0.0
shares = (author_totals / total_author_commits).tolist() if total_author_commits else []
bus_factor = {}
for threshold in (0.30, 0.50, 0.70):
    cumulative = 0.0
    count = 0
    for share in shares:
        cumulative += share
        count += 1
        if cumulative >= threshold:
            break
    bus_factor[str(int(threshold * 100))] = count if shares else 0

# R5: manual classification agreement; no accuracy claimed until own_category is filled.
if "own_category" in sample.columns:
    reviewed = sample[sample["own_category"].notna() & (sample["own_category"].astype(str).str.strip() != "")]
else:
    reviewed = pd.DataFrame()
n = len(reviewed)
correct = int((reviewed["tool_category"].astype(str) == reviewed["own_category"].astype(str)).sum()) if n else 0
accuracy = correct / n if n else None
if n:
    z = 1.96
    phat = accuracy
    denom = 1 + z*z/n
    center = (phat + z*z/(2*n)) / denom
    half = z * math.sqrt((phat*(1-phat)/n) + z*z/(4*n*n)) / denom
    wilson = [max(0, center-half), min(1, center+half)]
else:
    wilson = None

summary = {
    "commits_total": int(len(commits)),
    "commits_non_bot": int(len(real)),
    "authors_non_bot": int(real["author_id"].nunique()),
    "tags_total": int(len(tags)),
    "semver_tags": int(len(sem)),
    "semver_share": float(len(sem)/len(tags)) if len(tags) else None,
    "semver_transitions": transition_counts,
    "release_gap_median_days": float(pd.Series(gaps).median()) if gaps else None,
    "release_gap_max_days": float(max(gaps)) if gaps else None,
    "top3_author_commit_share": top3_share,
    "bus_factor_by_commit_share_threshold": bus_factor,
    "manual_sample_size": n,
    "manual_agreement_count": correct,
    "manual_accuracy": accuracy,
    "manual_accuracy_wilson_95": wilson,
    "evidence_present": int(evidence["present"].astype(bool).sum()),
    "evidence_total": int(len(evidence))
}
(OUT / "metrics_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

# Звіт із ключовими показниками в CSV.
pd.DataFrame([{"metric": k, "value": json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}
              for k, v in summary.items()]).to_csv(OUT / "summary.csv", index=False, encoding="utf-8-sig")

print(json.dumps(summary, ensure_ascii=False, indent=2))
print(f"Графіки та підсумок збережено в {OUT}")
if n == 0:
    print("УВАГА: sample30.csv ще не має ручних категорій. Заповни own_category і повтори запуск.")
