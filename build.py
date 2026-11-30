"""Build a standalone public website from the Artifact dashboard page.

The artifact version depends on the dashboard runtime for four things: the
`dash` API, the twelve datasets, the design tokens, and a document skeleton.
This supplies all four and writes a single self-contained index.html, plus the
original simulation sources so the provenance the runtime showed in its Sources
drawer stays available on a public page.

    python3 build.py   ->  ./dist/index.html  (+ dist/code/)
"""
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.join(os.path.dirname(HERE), "dash")
DIST = os.path.join(HERE, "dist")
SIMS = os.path.expanduser("~/Downloads")

TITLE = "Engineering a Super Agrobacterium"
DESC = ("A single broad-host-range Agrobacterium chassis: the build ladder, "
        "the statistics, and the design of the experiment that tests it.")
D3 = "https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"

SIM_FILES = ["power_sim.py", "power_sim2.py", "power_sim3.py",
             "stageE_power_glmmTMB.R"]


def main():
    src = open(os.path.join(DASH, "index.html")).read()

    style = re.search(r"<style>(.*?)</style>", src, re.S).group(1)
    script = re.search(r"<script>(.*)</script>", src, re.S).group(1)
    body = re.search(r'(<div class="se-wrap">.*?)\n<script>', src, re.S).group(1)

    # Datasets: ship rows only. Each file's `meta` embeds the full simulation
    # source, which is ~189KB of duplication across the twelve files; the
    # sources go to dist/code/ once instead, linked from the page.
    data = {}
    for name in sorted(os.listdir(os.path.join(DASH, "data"))):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(DASH, "data", name)) as f:
            data[name[:-5]] = json.load(f)["rows"]

    runtime_css = open(os.path.join(HERE, "runtime.css")).read()
    runtime_js = open(os.path.join(HERE, "runtime.js")).read()

    # </script> inside a JSON string would end the tag early.
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")

    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{DESC}">
<meta name="color-scheme" content="light dark">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{DESC}">
<meta property="og:type" content="website">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'><text y='13' font-size='13'>&#127793;</text></svg>">
<style>
{runtime_css}
</style>
<style>
{style}
</style>
</head>
<body>
{body}
<script src="{D3}" crossorigin="anonymous"></script>
<script>window.SE_DATA = {payload};</script>
<script>
{runtime_js}
</script>
<script>
{script}
</script>
</body>
</html>
"""

    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, "code"))
    with open(os.path.join(DIST, "index.html"), "w") as f:
        f.write(out)

    copied = []
    for name in SIM_FILES:
        p = os.path.join(SIMS, name)
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(DIST, "code", name))
            copied.append(name)
    parser = os.path.join(DASH, "parse_outputs.py")
    if os.path.exists(parser):
        shutil.copy2(parser, os.path.join(DIST, "code", "parse_outputs.py"))
        copied.append("parse_outputs.py")

    # .nojekyll keeps GitHub Pages from filtering files it thinks are drafts.
    open(os.path.join(DIST, ".nojekyll"), "w").close()

    kb = len(out) / 1024
    print(f"dist/index.html   {kb:.0f} KB")
    print(f"datasets inlined  {len(data)} ({len(payload)/1024:.0f} KB)")
    print(f"code/             {', '.join(copied)}")
    missing = [d for d in re.findall(r'data-draw="([a-z_]+)"', out)]
    print(f"data-draw targets {len(set(missing))} distinct")


if __name__ == "__main__":
    main()
