"""Parse the Stage E power-simulation text outputs into JSON datasets.

Reads   ~/Downloads/sim_outputs/power_sim*.txt  (printed tables from the sims)
Writes  ./data/<dataset>.json  as {rows, meta}
"""
import json, os, re, sys

SRC = os.path.expanduser("~/Downloads/sim_outputs")
SIMS = os.path.expanduser("~/Downloads")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(OUT, exist_ok=True)
SELF = open(os.path.abspath(__file__)).read()


def sections(text):
    """Split on '=====' banner blocks -> list of (header_text, body_lines)."""
    lines = text.splitlines()
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("====="):
            j = i + 1
            hdr = []
            while j < len(lines) and not lines[j].startswith("====="):
                hdr.append(lines[j]); j += 1
            k = j + 1
            body = []
            while k < len(lines) and not lines[k].startswith("====="):
                body.append(lines[k]); k += 1
            out.append(("\n".join(hdr), body))
            i = k
        else:
            i += 1
    return out


def cells(line):
    return [c.strip() for c in line.split("|")]


def table_rows(body, first_numeric=True):
    rows = []
    for ln in body:
        if "|" not in ln or ln.strip().startswith("-"):
            continue
        c = cells(ln)
        if first_numeric and not re.match(r"^[\d.]+$", c[0]):
            continue
        rows.append(c)
    return rows


def num(s):
    s = re.sub(r"\(.*?\)", "", s).replace(",", "").replace("x", "").strip()
    return float(s)


def save(name, rows, sim_file, extra_meta=()):
    meta = [{"label": "Simulation", "value": sim_file},
            {"label": sim_file, "value": open(os.path.join(SIMS, sim_file)).read(),
             "type": "code", "lang": "python"},
            {"label": "parse_outputs.py", "value": SELF, "type": "code", "lang": "python"},
            *extra_meta]
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump({"rows": rows, "meta": meta}, f, indent=1)
    print(f"{name}: {len(rows)} rows")


# ---------------- power_sim.py ----------------
t1 = open(os.path.join(SRC, "power_sim.txt")).read()
grid = []
cur = None
for ln in t1.splitlines():
    m = re.match(r"Baseline rate:\s*([\d.]+%)", ln)
    if m:
        cur = m.group(1); continue
    if cur and "|" in ln and "(total" in ln:
        c = cells(ln)
        n = int(num(c[0]))
        for eff, v in zip(["1.5x", "2x", "3x"], c[1:4]):
            grid.append({"baseline": cur, "explants": n, "effect": eff, "power": num(v)})
    if ln.startswith("REQUIRED"):
        cur = None
save("original_design", grid, "power_sim.py",
     [{"label": "Design", "value": "6 unpaired runs per arm, run CV 0.5, strict rule (non-inferior 8/8 AND superior 6/8 Holm)"}])

for hdr, body in sections(t1):
    if "WHICH CRITERION BINDS" in hdr:
        rows = [{"explants": int(num(c[0])), "composite": num(c[1]), "superior_6of8": num(c[2]),
                 "noninferior_8of8": num(c[3]), "per_species_superior": num(c[4])}
                for c in table_rows(body)]
        save("which_binds", rows, "power_sim.py",
             [{"label": "Scenario", "value": "baseline 1%, 2x effect, 6 unpaired runs"}])

# ---------------- power_sim2.py ----------------
t2 = open(os.path.join(SRC, "power_sim2.txt")).read()
for hdr, body in sections(t2):
    if hdr.strip().startswith("1."):
        rows = [{"explants": int(num(c[0])), "events": int(num(c[1])), "se": num(c[2])}
                for c in table_rows(body)]
        save("se_floor", rows, "power_sim2.py",
             [{"label": "Scenario", "value": "baseline 1%, 2x effect, 6 runs, CV 0.5; floor = sqrt(2*0.25/6) = 0.289"}])
    elif hdr.strip().startswith("2."):
        rows = [{"runs": int(num(c[0])), "se": num(c[1]), "per_species_superior": num(c[2]),
                 "superior_6of8": num(c[3]), "noninferior_8of8": num(c[4]),
                 "strict_rule": num(c[5]), "revised_rule": num(c[6])}
                for c in table_rows(body)]
        save("runs_lever", rows, "power_sim2.py",
             [{"label": "Scenario", "value": "baseline 1%, 2x effect, 200 explants, CV 0.5"}])
    elif hdr.strip().startswith("3."):
        rows = [{"cv": num(c[0]), "se": num(c[1]), "superior_6of8": num(c[2]),
                 "noninferior_8of8": num(c[3]), "strict_rule": num(c[4]), "revised_rule": num(c[5])}
                for c in table_rows(body)]
        save("cv_lever", rows, "power_sim2.py",
             [{"label": "Scenario", "value": "baseline 1%, 2x effect, 200 explants, 12 runs"}])

# ---------------- power_sim3.py ----------------
t3 = open(os.path.join(SRC, "power_sim3.txt")).read()
for hdr, body in sections(t3):
    if hdr.startswith("PAIRED vs UNPAIRED"):
        rows = [{"runs": int(num(c[0])), "design": c[1], "se": num(c[2]),
                 "per_species_superior": num(c[3]), "superior_6of8": num(c[4]),
                 "noninferior_8of8": num(c[5]), "strict_rule": num(c[6])}
                for c in table_rows(body)]
        save("paired_vs_unpaired", rows, "power_sim3.py",
             [{"label": "Scenario", "value": "baseline 1%, 2x effect, 200 explants, total CV 0.5, 80% of variance shared within a run"}])
    elif hdr.startswith("PAIRED, 12 units"):
        rows = []
        for ln in body:
            if "|" not in ln or ln.strip().startswith("-"):
                continue
            c = cells(ln)
            if not c[0].endswith("%"):
                continue
            ok = not c[2].startswith(">")
            rows.append({"design": f"{c[0]} baseline, {c[1]} effect",
                         "baseline": c[0], "effect": c[1],
                         "explants": int(num(c[2])) if ok else None,
                         "power": num(c[3]) if ok else None,
                         "total_explants": int(num(c[4])) if ok else None,
                         "reachable": "yes" if ok else "no"})
        save("recommended_design", rows, "power_sim3.py",
             [{"label": "Design", "value": "paired, 12 runs per arm, total CV 0.5, strict rule; explant grid 50-3200 per arm per run"}])


# ---------------- added: more tables ----------------
for hdr, body in sections(t1):
    if hdr.startswith("SENSITIVITY"):
        rows = []
        for c in table_rows(body):
            for n, v in zip([200, 400, 800], c[1:4]):
                rows.append({"sd_log_effect": num(c[0]), "explants": n, "power": num(v),
                             "interpretation": c[4]})
        save("host_dependence", rows, "power_sim.py",
             [{"label": "Scenario", "value": "mean effect 2x, 1% baseline, 6 unpaired runs; species effects vary log-normally"}])

for hdr, body in sections(t2):
    if hdr.strip().startswith("4."):
        rows = []
        for ln in body:
            c = cells(ln) if "|" in ln else []
            if len(c) >= 7 and c[0].endswith("%"):
                rows.append({"design": f"{c[0]} baseline, {c[1].replace('.0x','x')} effect",
                             "baseline": c[0], "effect": c[1], "runs": int(num(c[2])),
                             "cv": num(c[3]), "explants": int(num(c[4])), "power": num(c[5]),
                             "total_explants": int(num(c[6]))})
        save("revised_rule_designs", rows, "power_sim2.py",
             [{"label": "Rule", "value": "pooled random-effects superiority AND non-inferior in 8/8"}])

for hdr, body in sections(t3):
    if hdr.startswith("PAIRED DESIGN: explants needed"):
        rows = []
        for ln in body:
            c = cells(ln) if "|" in ln else []
            if len(c) >= 5 and c[0].endswith("%"):
                ok = not c[2].startswith(">")
                rows.append({"design": f"{c[0]} baseline, {c[1]} effect", "baseline": c[0], "effect": c[1],
                             "explants": int(num(c[2])) if ok else None,
                             "power": num(c[3]) if ok else None,
                             "total_explants": int(num(c[4])) if ok else None,
                             "reachable": "yes" if ok else "no"})
        save("paired_6_runs", rows, "power_sim3.py",
             [{"label": "Design", "value": "paired, 6 runs per arm, total CV 0.5, strict rule"}])

# ---------------- stageE_power_glmmTMB.R ----------------
tr = open(os.path.join(SRC, "stageE_power_glmmTMB.txt")).read()
lab = {"superiority >=6/8": "Better in 6 of 8 species",
       "non-inferiority 8/8": "Not worse in all 8 species",
       "COMPOSITE success rule": "Full success rule"}
rows = []
for k, v in lab.items():
    m = re.search(r"power, " + re.escape(k) + r"\s*:\s*([\d.]+)", tr)
    rows.append({"criterion": v, "power": float(m.group(1))})
m = re.search(r"convergence failures\s*:\s*(\d+)\s*/\s*(\d+)", tr)
fails, total = int(m.group(1)), int(m.group(2))
rmeta = [{"label": "Simulation", "value": "stageE_power_glmmTMB.R"},
         {"label": "stageE_power_glmmTMB.R", "value": open(os.path.join(SIMS, "stageE_power_glmmTMB.R")).read(),
          "type": "code", "lang": "r"},
         {"label": "parse_outputs.py", "value": SELF, "type": "code", "lang": "python"},
         {"label": "Design", "value": "12 paired runs, 800 explants/arm/run, 1% baseline, 2x effect, run CV 0.45, arm CV 0.22"},
         {"label": "Simulated studies", "value": str(total)},
         {"label": "Model fits that failed", "value": f"{fails} of {total}"},
         {"label": "R output", "value": tr, "type": "code"}]
with open(os.path.join(OUT, "glmm_check.json"), "w") as f:
    json.dump({"rows": rows, "meta": rmeta}, f, indent=1)
print("glmm_check:", rows, fails, total)
