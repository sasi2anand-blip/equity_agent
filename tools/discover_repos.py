#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

"""
Repo Discovery Agent for equity_agent project
Autonomously finds GitHub repos relevant to:
- Porter's Five Forces analysis
- Fine-tuning LLMs for financial/market analysis
- RAG systems for document indexing
- FMCG market research

Run periodically (daily/weekly) via scheduled task or GitHub Actions
Results saved to discoveries/repos_found.json
"""

import json
import os
from pathlib import Path
from datetime import datetime
from urllib.request import urlopen, Request

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DISCOVERIES_DIR = PROJECT_ROOT / "discoveries"
DISCOVERIES_DIR.mkdir(exist_ok=True)

# Queries optimized for equity_agent's needs
DISCOVERY_QUERIES = [
    # RAG & Knowledge Management
    ("RAG retrieval augmented generation Python", "RAG system"),
    ("LanceDB vector search", "Vector database"),
    ("Qdrant semantic search", "Vector database"),
    ("KùzuDB knowledge graph", "Knowledge graph"),

    # Fine-tuning
    ("Fine-tuning LLM Python", "Fine-tuning"),
    ("LLaMA fine-tuning adapter", "Fine-tuning"),
    ("Parameter-efficient fine-tuning PEFT", "Fine-tuning"),

    # Financial & Market Analysis
    ("Porter five forces framework Python", "Analysis framework"),
    ("Financial analysis LLM", "Finance LLM"),
    ("FMCG market research data", "Market data"),

    # Data Collection & Processing
    ("Web scraping Python Playwright", "Data collection"),
    ("PDF text extraction OCR", "PDF processing"),
    ("BSE NSE stock data API", "Financial data"),

    # Domain Knowledge
    ("FMCG supply chain analysis", "FMCG domain"),
    ("Consumer goods industry report", "FMCG domain"),
    ("India market research data", "India market"),
]

def search_github(query: str, api_key: str = None, max_results: int = 3) -> list:
    """Search GitHub API for repositories."""
    results = []
    try:
        safe_query = query.replace(" ", "+")
        url = f"https://api.github.com/search/repositories?q={safe_query}&sort=stars&order=desc&per_page={max_results}"

        headers = {"Accept": "application/vnd.github.v3+json"}
        if api_key:
            headers["Authorization"] = f"token {api_key}"

        req = Request(url, headers=headers)
        with urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())

            for item in data.get("items", []):
                results.append({
                    "name": item["name"],
                    "owner": item["owner"]["login"],
                    "url": item["html_url"],
                    "stars": item["stargazers_count"],
                    "forks": item["forks_count"],
                    "description": (item["description"] or "")[:150],
                    "language": item.get("language", "N/A"),
                    "updated": item["updated_at"][:10],
                    "category": query.split(" - ")[-1] if " - " in query else "General",
                })
    except Exception as e:
        print(f"⚠️  Error searching '{query}': {e}")

    return results

def discover_all() -> dict:
    """Discover all relevant repos."""
    api_key = None
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith("GITHUB_TOKEN="):
                api_key = line.split("=", 1)[1].strip()

    all_repos = {}
    total = 0

    print("🔍 Discovering relevant GitHub repos for equity_agent...\n")

    for query, category in DISCOVERY_QUERIES:
        print(f"  Searching: {query}...", end=" ", flush=True)
        repos = search_github(query, api_key, max_results=3)
        if repos:
            print(f"✅ Found {len(repos)}")
            all_repos[category] = repos
            total += len(repos)
        else:
            print("⚠️  No results")

    # Deduplicate by repo URL
    seen = set()
    deduped = {}
    for category, repos in all_repos.items():
        deduped[category] = []
        for repo in repos:
            if repo["url"] not in seen:
                seen.add(repo["url"])
                deduped[category].append(repo)

    result = {
        "project": "equity_agent",
        "industry": "FMCG",
        "timestamp": datetime.now().isoformat(),
        "total_repos": total,
        "categories": deduped,
        "usage": {
            "RAG system": "Use for: Document indexing, semantic search of annual reports",
            "Vector database": "Use for: Store & retrieve document embeddings",
            "Knowledge graph": "Use for: Connect entities (suppliers, competitors, products)",
            "Fine-tuning": "Use for: Adapt LLMs to Indian FMCG terminology",
            "Analysis framework": "Use for: Structure Porter's Five Forces output",
            "Data collection": "Use for: Scrape financial statements, market data",
            "PDF processing": "Use for: Convert PDFs to markdown (already done: 2,349 files)",
            "Financial data": "Use for: Live stock prices, commodity rates",
            "FMCG domain": "Use for: Domain knowledge on FMCG specifics",
            "India market": "Use for: India-specific insights, regulatory data",
        }
    }

    return result

def main():
    print("\n" + "="*70)
    print("  EQUITY AGENT - AUTONOMOUS REPO DISCOVERY")
    print("="*70 + "\n")

    discoveries = discover_all()

    # Save results
    output_file = DISCOVERIES_DIR / "repos_found.json"
    output_file.write_text(json.dumps(discoveries, indent=2))

    print(f"\n{'='*70}")
    print(f"✅ Discovery complete!")
    print(f"📊 Total repos found: {discoveries['total_repos']}")
    print(f"💾 Results saved to: {output_file}")
    print(f"{'='*70}\n")

    # Show summary
    print("📂 Repos by category:\n")
    for category, repos in discoveries["categories"].items():
        print(f"  {category}: {len(repos)} repos")
        for repo in repos[:2]:  # Show top 2
            print(f"    - {repo['name']} ({repo['stars']} ⭐) by {repo['owner']}")

    print("\n💡 Next steps:")
    print("  1. Review discoveries/repos_found.json")
    print("  2. Star relevant repos on GitHub")
    print("  3. Consider integrating top repos into your workflow")
    print("  4. Schedule this script to run weekly via cron or GitHub Actions")

if __name__ == "__main__":
    main()
