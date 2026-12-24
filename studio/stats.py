#!/usr/bin/env python3
"""Asks GitHub for the numbers on the telemetry card and writes studio/data/stats.json.
Needs GITHUB_TOKEN; the one a workflow gets is enough. Only public repositories are counted for languages."""
import json
import os
import tomllib
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = tomllib.loads((ROOT / "profile.toml").read_text())
FILE = ROOT / "studio/data/stats.json"


def ask(query, **variables):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
                                 {"Authorization": f'bearer {os.environ["GITHUB_TOKEN"]}', "User-Agent": "profile-studio"})
    with urllib.request.urlopen(req, timeout=30) as r:
        answer = json.load(r)
    if answer.get("errors"):
        raise SystemExit(f'GitHub said: {answer["errors"]}')
    return answer["data"]


def main():
    cal = ask("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}",
              u=CFG["me"]["login"])["user"]["contributionsCollection"]["contributionCalendar"]
    days = sorted([d["date"], d["contributionCount"]] for w in cal["weeks"] for d in w["contributionDays"])
    langs = Counter()
    for owner in CFG["telemetry"]["owners"]:
        repos = ask("""query($o:String!){repositoryOwner(login:$o){repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){
            nodes{languages(first:20){edges{size node{name}}}}}}}""", o=owner)["repositoryOwner"]["repositories"]["nodes"]
        for r in repos:
            for e in r["languages"]["edges"]:
                langs[e["node"]["name"]] += e["size"]
    if not days or not langs:
        raise SystemExit("GitHub sent an empty answer; the old numbers stay")
    FILE.write_text(json.dumps({"days": days, "languages": langs.most_common()}, separators=(",", ":")) + "\n")
    print(f"{sum(c for _, c in days)} contributions, {len(langs)} languages")


main()
