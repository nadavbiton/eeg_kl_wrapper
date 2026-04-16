from __future__ import annotations

from collections.abc import Iterable


def prompt_multi_select(title: str, options: list[str]) -> list[str]:
    if not options:
        return []
    print(f"\nSelect {title} (comma-separated indexes, names, or 'all'):")
    for idx, val in enumerate(options, start=1):
        print(f"  {idx}. {val}")
    raw = input(f"{title}> ").strip()
    if not raw or raw.lower() == "all":
        return list(options)

    chosen: set[str] = set()
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    for part in parts:
        if part.isdigit():
            num = int(part)
            if 1 <= num <= len(options):
                chosen.add(options[num - 1])
            continue
        for opt in options:
            if opt.lower() == part.lower():
                chosen.add(opt)
                break
    return [x for x in options if x in chosen]


def sorted_unique(values: Iterable[str]) -> list[str]:
    return sorted(set(values))
