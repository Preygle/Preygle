"""Rewrite the contributions section of README.md from live GitHub data.

Standard library only. Needs GITHUB_TOKEN (the workflow's own token is enough).
"""
import json
import os
import re
import urllib.request
from html import escape
from pathlib import Path

USER = "Preygle"
MIN_STARS = 100  # leave out class projects and the like
REVIEW_REPOS = ["unslothai/unsloth", "ggml-org/llama.cpp"]  # open PRs worth showing
README = Path(__file__).resolve().parent.parent / "README.md"

QUERY = """
query($merged:String!,$open:String!){
  merged:search(query:$merged,type:ISSUE,first:100){nodes{...pr}}
  open:search(query:$open,type:ISSUE,first:100){nodes{...pr}}
}
fragment pr on PullRequest{title url number
  repository{name nameWithOwner isFork url stargazerCount}}
"""


def fetch():
    body = {"query": QUERY, "variables": {
        "merged": f"is:pr is:merged author:{USER} -user:{USER} sort:updated-desc",
        "open": f"is:pr is:open author:{USER} " + " ".join(f"repo:{r}" for r in REVIEW_REPOS)}}
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps(body).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-build"})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(out["errors"])
    return out["data"]


def clean(title):
    """'fix(gpus): return x' -> 'Return x'"""
    t = re.sub(r"^\s*(:\w+:\s*)?\w+\s*(\([^)]*\))?\s*:\s+", "", title).strip()
    return escape(t[:1].upper() + t[1:], quote=False).replace("|", "\\|").replace("@", "&#64;")


def label(repo):
    """Short name, but a fork keeps its owner so it is not taken for the original."""
    return escape(repo["nameWithOwner"] if repo["isFork"] else repo["name"])


def by_repo(prs):
    groups = {}
    for pr in prs:
        groups.setdefault(pr["repository"]["nameWithOwner"], []).append(pr)
    return sorted(groups.values(), key=lambda g: -g[0]["repository"]["stargazerCount"])


def section(merged, review):
    rows = [f"**{sum(map(len, merged))} pull requests merged into {len(merged)} projects**", "",
            "| Project | Stars | What I changed |", "| :-- | :-- | :-- |"]
    for g in merged:
        r = g[0]["repository"]
        prs = "<br>".join(f"{clean(p['title'])} [#{p['number']}]({p['url']})" for p in g)
        rows.append(f"| [**{label(r)}**]({r['url']}) | {r['stargazerCount'] / 1000:.1f}k | {prs} |")
    if review:
        rows += ["", "**In review:** " + "; ".join(
            f"[{label(g[0]['repository'])}]({g[0]['repository']['url']}) "
            + ", ".join(f"[#{p['number']}]({p['url']})" for p in g) for g in review)]
    return "\n".join(rows)


def main():
    data = fetch()
    merged = by_repo([p for p in data["merged"]["nodes"] if p["repository"]["stargazerCount"] >= MIN_STARS])
    text = README.read_text(encoding="utf-8")
    new, n = re.subn(r"(<!-- contributions:start -->).*?(<!-- contributions:end -->)",
                     lambda m: f"{m[1]}\n{section(merged, by_repo(data['open']['nodes']))}\n{m[2]}", text, flags=re.S)
    if n != 1:
        raise SystemExit("README contribution markers missing")
    README.write_text(new, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
