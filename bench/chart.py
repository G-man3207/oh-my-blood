#!/usr/bin/env python3
"""Draws the README's picture: python3 bench/chart.py < bench/results.json > bench/results.svg"""
import json, sys

data = json.load(sys.stdin)
omb, omp = data["omb"], data["omp"]
ms = lambda v: f"{v / 1000:.2f} s" if v >= 500 else f"{v:.0f} ms" if v >= 10 else f"{v:.1f} ms"
mb = lambda v: f"{v:.0f} MB" if v >= 10 else f"{v:.1f} MB"
ROWS = [
    ("Program size", "one file, installed", "program_mb", mb),
    ("Start", "launch to first prompt sent", "prompt_ms", ms),
    ("Memory", "open and idle", "memory_mb", mb),
    ("Processor", "one core, while text streams in", "stream_cpu_percent", lambda v: f"{v:.0f}%"),
    ("Per tool call", "the harness's own time", "tool_step_ms", ms),
    ("Instructions", "sent with every new session", "request_tokens", lambda v: f"{v / 1000:.1f}k tokens"),
]
WIDTH, LEFT, BAR, TOP, STEP = 880, 270, 390, 112, 62
height = TOP + STEP * len(ROWS) + 34
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" font-family="{FONT}" role="img" aria-labelledby="t">',
    '<title id="t">Oh My Blood compared with oh-my-pi: ' + "; ".join(f"{n} {f(omb[k])} against {f(omp[k])}" for n, _, k, f in ROWS) + "</title>",
    f'<rect width="{WIDTH}" height="{height}" rx="12" fill="#0b0b0b"/>',
    '<path d="M41 28c6 9 10 14 10 20a10 10 0 0 1-20 0c0-6 4-11 10-20z" fill="#ff4258"/>',
    '<text x="66" y="52" font-size="20" font-weight="700" fill="#f2f2f2">oh my blood</text>',
    '<rect x="30" y="76" width="10" height="10" rx="2" fill="#ff4258"/><text x="48" y="86" font-size="13" fill="#f2f2f2">omb ' + omb["version"] + ', in Blood</text>',
    '<rect x="222" y="76" width="10" height="10" rx="2" fill="#4a4a4a"/><text x="240" y="86" font-size="13" fill="#a2a2a2">oh-my-pi ' + omp["version"] + ', which it was rewritten from</text>',
    f'<text x="{WIDTH - 30}" y="86" font-size="13" fill="#a2a2a2" text-anchor="end">shorter is better</text>',
]
for i, (name, note, key, show) in enumerate(ROWS):
    y = TOP + STEP * i
    ours, theirs = omb[key], omp[key]
    out += [
        f'<text x="30" y="{y + 17}" font-size="15" font-weight="600" fill="#f2f2f2">{name}</text>',
        f'<text x="30" y="{y + 36}" font-size="12" fill="#8a8a8a">{note}</text>',
        f'<rect x="{LEFT}" y="{y + 4}" width="{max(3, BAR * ours / theirs):.1f}" height="14" rx="2" fill="#ff4258"/>',
        f'<text x="{LEFT + max(3, BAR * ours / theirs) + 9:.1f}" y="{y + 16}" font-size="13" font-weight="600" fill="#f2f2f2">{show(ours)}</text>',
        f'<rect x="{LEFT}" y="{y + 24}" width="{BAR}" height="14" rx="2" fill="#4a4a4a"/>',
        f'<text x="{LEFT + BAR + 9}" y="{y + 36}" font-size="13" fill="#a2a2a2">{show(theirs)}</text>',
        f'<text x="{WIDTH - 30}" y="{y + 28}" font-size="20" font-weight="700" fill="#ff4258" text-anchor="end">{theirs / ours:.0f}×</text>',
    ]
out += [f'<text x="30" y="{height - 16}" font-size="11" fill="#8a8a8a">Same machine, same fake model server, empty settings, medians. bench/run.py repeats it.</text>', "</svg>"]
print("\n".join(out))
