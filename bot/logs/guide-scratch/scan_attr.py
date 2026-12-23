#!/usr/bin/env python3
# Read-only scan: list call sites of query_str/cor/int/spi/cps/per/con/kar in mudlib
import os

ROOT = "/home/user/project/mud_player/mud-migration-20261130/MUD-ES2/mudlib"
OUT = "/home/user/project/mud_player/mud-migration-20261130/bot/logs/guide-scratch/attr_calls.txt"

pats = ["query_str", "query_cor", "query_int", "query_spi", "query_cps",
        "query_per", "query_con", "query_kar"]

lines_out = []
for dirpath, dirnames, filenames in os.walk(ROOT):
    if "/doc" in dirpath:
        continue
    for fn in filenames:
        if not fn.endswith((".c", ".h")):
            continue
        path = os.path.join(dirpath, fn)
        rel = os.path.relpath(path, ROOT)
        if rel == "feature/attribute.c":
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f, 1):
                    for p in pats:
                        if p + "(" in line:
                            lines_out.append(f"{rel}:{i}: {line.rstrip()[:150]}")
        except OSError:
            pass

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines_out))
print(f"{len(lines_out)} call sites written to {OUT}")
