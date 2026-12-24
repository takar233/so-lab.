#!/usr/bin/env python3
"""Експорт метрик Git-репозиторію у CSV. Використання: python repo_metrics.py repo"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

BOT_RE = re.compile(r"(bot\b|\[bot\]|dependabot|renovate)", re.I)
CATEGORY_RULES = [
    ("corrective", re.compile(r"\b(fix|bug|bugfix|repair|crash|regression|error)\b", re.I)),
    ("adaptive", re.compile(r"\b(compat|support|upgrade|python [0-9]|dependency|migrate|migration|platform)\b", re.I)),
    ("perfective", re.compile(r"\b(add|feature|improve|enhance|refactor|performance|docs|format|style)\b", re.I)),
    ("preventive", re.compile(r"\b(security|hardening|cleanup|lint|typing|type hint|test)\b", re.I)),
]

def git(repo: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(repo), *args], text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.strip()}")
    return p.stdout

def classify(message: str) -> str:
    for category, pattern in CATEGORY_RULES:
        if pattern.search(message):
            return category
    return "uncategorized"

def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("repo", nargs="?", default="repo", help="шлях до клонованого Git-репозиторію")
    parser.add_argument("--out", default=".", help="папка для CSV")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if not (repo / ".git").exists():
        raise SystemExit(f"Не знайдено .git у {repo}. Спочатку виконай git clone.")

    # Один прохід історії: метадані комітів і numstat-файли.
    raw = git(repo, "log", "--all", "--date=iso-strict",
              "--format=@@@%H%x1f%ad%x1f%an%x1f%ae%x1f%P%x1f%s",
              "--numstat")
    commits, file_rows = [], []
    current = None
    for line in raw.splitlines():
        if line.startswith("@@@"):
            parts = line[3:].split("\x1f")
            if len(parts) != 6:
                current = None
                continue
            sha, date, author, email, parents, subject = parts
            author_id = hashlib.sha256(email.lower().encode()).hexdigest()[:12] if email else "unknown"
            current = {
                "hash": sha, "date": date, "year": date[:4], "author_id": author_id,
                "author_name": author, "is_bot": bool(BOT_RE.search(author + " " + email)),
                "is_merge": len(parents.split()) > 1, "parents": len(parents.split()),
                "subject": subject, "category": classify(subject),
                "files_changed": 0, "additions": 0, "deletions": 0
            }
            commits.append(current)
        elif current and line.strip():
            parts = line.split("\t", 2)
            if len(parts) != 3:
                continue
            add, delete, filename = parts
            # Binary files are marked '-' and counted as zero line changes.
            a = int(add) if add.isdigit() else 0
            d = int(delete) if delete.isdigit() else 0
            current["files_changed"] += 1
            current["additions"] += a
            current["deletions"] += d
            file_rows.append((current["author_id"], filename, current["hash"], current["is_bot"]))

    commit_fields = ["hash", "date", "year", "author_id", "author_name", "is_bot",
                     "is_merge", "parents", "subject", "category", "files_changed",
                     "additions", "deletions"]
    write_csv(out / "commits.csv", commits, commit_fields)

    # Власник файлу — автор з найбільшою кількістю комітів, що торкалися файлу.
    per_file = defaultdict(Counter)
    for author_id, filename, sha, is_bot in file_rows:
        per_file[filename][author_id] += 1
    ownership = []
    for filename, counts in sorted(per_file.items()):
        owner, owner_commits = counts.most_common(1)[0]
        total = sum(counts.values())
        ownership.append({
            "file": filename, "owner_id": owner, "owner_commits": owner_commits,
            "total_file_commits": total, "owner_share": round(owner_commits / total, 4),
            "contributors": len(counts)
        })
    write_csv(out / "ownership.csv", ownership,
              ["file", "owner_id", "owner_commits", "total_file_commits", "owner_share", "contributors"])

    # Теги та розмір дерева файлів для кожного тегу.
    tag_text = git(repo, "for-each-ref", "--sort=creatordate",
                   "--format=%(refname:short)%09%(creatordate:iso8601-strict)%09%(objectname)%09%(contents:subject)",
                   "refs/tags")
    semver_re = re.compile(r"^v?(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")
    tags = []
    for line in tag_text.splitlines():
        cols = line.split("\t", 3)
        if len(cols) < 3:
            continue
        name, date, sha = cols[:3]
        subject = cols[3] if len(cols) > 3 else ""
        m = semver_re.match(name)
        size_text = git(repo, "ls-tree", "-r", "-l", name)
        sizes, count = 0, 0
        for row in size_text.splitlines():
            cols2 = row.split()
            if len(cols2) >= 4 and cols2[3].isdigit():
                sizes += int(cols2[3]); count += 1
        tags.append({
            "tag": name, "date": date, "commit": sha, "subject": subject,
            "is_semver": bool(m), "major": int(m.group(1)) if m else "",
            "minor": int(m.group(2)) if m else "", "patch": int(m.group(3)) if m else "",
            "prerelease": m.group(4) if m else "",
            "tracked_files": count, "tree_bytes": sizes
        })
    write_csv(out / "tags.csv", tags,
              ["tag", "date", "commit", "subject", "is_semver", "major", "minor",
               "patch", "prerelease", "tracked_files", "tree_bytes"])

    # 13 слідів інженерної якості. Наявність артефакту — індикатор практики, не доказ якості.
    checks = [
        ("README", ["README.md", "README.rst"], "Опис призначення та використання"),
        ("LICENSE", ["LICENSE", "LICENSE.txt"], "Правові умови використання"),
        ("tests", ["tests", "test"], "Функціональна перевірка"),
        ("docs", ["docs", "documentation"], "Документація"),
        ("security", ["SECURITY.md", ".github/SECURITY.md"], "Політика безпеки"),
        ("contributing", ["CONTRIBUTING.md"], "Правила внеску"),
        ("CI workflows", [".github/workflows"], "Автоматизовані перевірки"),
        ("issue templates", [".github/ISSUE_TEMPLATE"], "Структуровані повідомлення про проблеми"),
        ("pre-commit", [".pre-commit-config.yaml"], "Автоматичний контроль стилю"),
        ("project config", ["pyproject.toml"], "Конфігурація та метадані пакета"),
        ("changelog", ["CHANGES.md", "CHANGELOG.md", "NEWS.md"], "Історія змін"),
        ("source code", ["src"], "Основний програмний код"),
        ("type/static checks", ["mypy.ini", ".mypy.ini", "tox.ini", ".flake8"], "Статичні перевірки/налаштування")
    ]
    tracked = set(git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
    evidence = []
    for key, paths, meaning in checks:
        found = [p for p in paths if p in tracked or any(x.startswith(p.rstrip("/") + "/") for x in tracked)]
        evidence.append({"indicator": key, "present": bool(found), "matched_paths": "; ".join(found),
                         "interpretation": meaning, "manual_review": "TODO"})
    write_csv(out / "evidence.csv", evidence,
              ["indicator", "present", "matched_paths", "interpretation", "manual_review"])

    # Розмір за релізами: два показники — кількість файлів та байти дерева.
    release_rows = [{"tag": t["tag"], "date": t["date"],
                     "tracked_files": t["tracked_files"], "tree_bytes": t["tree_bytes"]}
                    for t in tags]
    write_csv(out / "release_size.csv", release_rows,
              ["tag", "date", "tracked_files", "tree_bytes"])

    # Детермінована вибірка до 30 комітів, окремо від ботів та merge-комітів.
    candidates = [c for c in commits if not c["is_bot"] and not c["is_merge"]]
    candidates.sort(key=lambda x: x["hash"])
    # Відтворювана псевдовипадкова вибірка без залежності від numpy.
    import random
    rng = random.Random(42)
    sample = rng.sample(candidates, min(30, len(candidates))) if candidates else []
    sample.sort(key=lambda x: x["date"])
    sample_rows = []
    for c in sample:
        sample_rows.append({
            "hash": c["hash"], "date": c["date"], "subject": c["subject"],
            "tool_category": c["category"], "own_category": "",
            "same": "", "notes": "Заповнити після перегляду diff"
        })
    write_csv(out / "sample30.csv", sample_rows,
              ["hash", "date", "subject", "tool_category", "own_category", "same", "notes"])

    summary = {
        "repository": "psf/black", "head": git(repo, "rev-parse", "HEAD").strip(),
        "commits_total": len(commits), "commits_non_bot": sum(not c["is_bot"] for c in commits),
        "merge_commits": sum(c["is_merge"] for c in commits),
        "authors_non_bot": len({c["author_id"] for c in commits if not c["is_bot"]}),
        "tags_total": len(tags), "semver_tags": sum(bool(t["is_semver"]) for t in tags),
        "evidence_present": sum(bool(e["present"]) for e in evidence),
        "evidence_total": len(evidence), "sample_size": len(sample)
    }
    (out / "metrics_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\\nСтворено commits.csv, tags.csv, ownership.csv, evidence.csv, release_size.csv, sample30.csv.")

if __name__ == "__main__":
    main()
