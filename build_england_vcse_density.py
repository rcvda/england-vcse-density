#!/usr/bin/env python3
"""build_england_vcse_density.py — England VCSE-density benchmark, like-for-like with the
Tees Valley State of the Sector figure, computed from the national statutory registers.

Universe — the same four registered segments as RCVDA's Tees Valley State of the Sector
pipeline (rcvda/tees-valley-vcse-sector), counted the same way:

  Charities  Charity Commission (England & Wales) publicextract.charity — main charities
             (linked_charity_number = 0), active = charity_registration_status == "Registered"
  CICs       Companies House BasicCompanyData — CompanyCategory == "Community Interest
             Company", active = CompanyStatus starts with "Active"
  Societies  FCA Mutuals Public Register SocietyList — active = Society Status starts "Registered"
  CASCs      HMRC CASC register CLUB-HISTORY — active = on_latest_list == yes

Based-in: each organisation is placed by its registered-office postcode -> ONSPD country
(ctry) and local authority (lad). England = E92000001 — the same registered-office basis
as the Tees Valley figure. PLACED-ONLY: an organisation with no postcode, or a postcode not
in ONSPD, is not counted in a geography (the same treatment the FTC pipeline gives an org it
cannot geocode — so the England benchmark and the Tees Valley figure exclude unplaceable
organisations on the same basis, keeping the comparison like-for-like).

Benchmark = England active VCSE count / England mid-2025 population (ONS) x 10,000.

Reconciliation gate: --scope both also computes Tees Valley on the identical rules, to
confirm the register-derived method reproduces the published FTC Tees Valley figure before
the England figure is trusted.

Standard library only. Reads the registers under --data; writes the benchmark JSON to --out.

Author: Peter Neal (https://orcid.org/0009-0005-8101-5785). Publisher: RCVDA.
"""
from __future__ import annotations
import argparse, csv, glob, io, json, re, sys, zipfile, datetime as dt
from pathlib import Path

ENG = "E92000001"
TV_LADS = {"E06000001": "Hartlepool", "E06000002": "Middlesbrough", "E06000003": "Redcar & Cleveland",
           "E06000004": "Stockton-on-Tees", "E06000005": "Darlington"}
# North East statistical region (12 LAs = Tees Valley 5 + North East CA 7)
NE_LADS = set(TV_LADS) | {"E06000047", "E08000037", "E08000021", "E08000022",
                          "E06000057", "E08000023", "E08000024"}
ENGLAND_POP_MID2025 = 58834812   # ONS mid-2025, E92000001 (Nomis NM_2002_1)
PC_RE = re.compile(r"\b([A-Z]{1,2}[0-9][0-9A-Z]?)\s*([0-9][A-Z]{2})\b")

def nk(s):
    return re.sub(r"\s+", "", (s or "").upper())

def pc_in_text(s):
    m = PC_RE.search((s or "").upper())
    return (m.group(1) + m.group(2)) if m else ""

def load_lookup(data: Path):
    """postcode(nospace) -> (ctry, lad), from the ONSPD multi_csv area files."""
    d = data / "Office for National Statistics (ONS)/Post Code Data/ONS Postcode Directory (ONSPD) Aug 2026/Data/multi_csv"
    files = sorted(glob.glob(str(d / "ONSPD_AUG_2026_UK_*.csv")))
    if not files:
        sys.exit(f"ONSPD multi_csv not found under {d}")
    ctry, lad = {}, {}
    for p in files:
        with open(p, newline="", encoding="utf-8-sig") as f:
            r = csv.DictReader(f)
            pcf = next(c for c in r.fieldnames if c.lower() in ("pcds", "pcd"))
            ctf = next(c for c in r.fieldnames if c.lower().startswith("ctry"))
            ldf = next(c for c in r.fieldnames if c.lower().startswith("lad"))
            for row in r:
                k = nk(row[pcf])
                if k:
                    ctry[k] = row[ctf].strip(); lad[k] = row[ldf].strip()
    return ctry, lad

def charities(data: Path):
    cc = sorted(glob.glob(str(data / "Charity Commission for England & Wales/Register Extract *")))[-1]
    z = zipfile.ZipFile(next(Path(cc).glob("*_publicextract.charity.zip")))
    inner = z.namelist()[0]
    raw = z.read(inner).decode("utf-8-sig", errors="replace")
    lines = raw.splitlines(); hdr = lines[0].split("\t"); ix = {h: i for i, h in enumerate(hdr)}
    def g(v, name):
        i = ix.get(name); return v[i] if i is not None and i < len(v) else ""
    out, date = [], Path(cc).name.split()[-1]
    for ln in lines[1:]:
        v = ln.split("\t")
        if len(v) < len(hdr) - 2: continue
        if str(g(v, "linked_charity_number")).strip() not in ("0", "", "0.0"): continue
        active = (g(v, "charity_registration_status") or "").strip() == "Registered"
        out.append((active, nk(g(v, "charity_contact_postcode"))))
    return out, date

def cics(data: Path, edition: str = ""):
    spec = edition or sorted(glob.glob(str(data / "Companies House/BasicCompanyDataAsOneFile-*.zip")))[-1]
    date = re.search(r"(\d{4}-\d{2}-\d{2})", Path(spec).name).group(1)
    out = []
    z = zipfile.ZipFile(spec); inner = [x for x in z.namelist() if x.lower().endswith(".csv")][0]
    with z.open(inner) as fh:
        r = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", errors="replace"))
        c = {k.strip().lower(): k for k in r.fieldnames}
        cat, sta, pcf = c["companycategory"], c["companystatus"], c["regaddress.postcode"]
        for row in r:
            if (row.get(cat, "") or "").strip() != "Community Interest Company": continue
            active = (row.get(sta, "") or "").strip().startswith("Active")
            out.append((active, nk(row.get(pcf, ""))))
    return out, date

def societies(data: Path):
    f = sorted(glob.glob(str(data / "Financial Conduct Authority (FCA)/Mutuals Public Register/20??-??-??-SocietyList.csv")))[-1]
    out = []
    with open(f, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.DictReader(fh):
            active = (r.get("Society Status") or "").strip().startswith("Registered")
            out.append((active, pc_in_text(r.get("Society Address"))))
    return out, Path(f).name[:10]

def cascs(data: Path):
    f = data / "HM Revenue & Customs (HMRC)/CASC Register/CLUB-HISTORY.csv"
    out = []
    with open(f, newline="", encoding="utf-8-sig", errors="replace") as fh:
        r = csv.DictReader(fh); c = {k.strip().lower(): k for k in r.fieldnames}
        onf, pcf = c.get("on_latest_list"), c.get("postcode")
        for row in r:
            active = (row.get(onf, "") or "").strip().lower() in ("yes", "true", "1", "y")
            out.append((active, nk(row.get(pcf, ""))))
    return out

def count(recs, ctry, lad, scope):
    n = 0
    for active, pc in recs:
        if not active: continue
        if scope == "england" and ctry.get(pc) == ENG: n += 1
        elif scope == "northeast" and lad.get(pc) in NE_LADS: n += 1
        elif scope == "teesvalley" and lad.get(pc) in TV_LADS: n += 1
    return n

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--cic-edition", default="")
    ap.add_argument("--scope", choices=["england", "both", "all"], default="both")
    a = ap.parse_args()
    data = Path(a.data); today = dt.date.today().isoformat()
    ctry, lad = load_lookup(data)
    ch, ch_d = charities(data)
    ci, ci_d = cics(data, a.cic_edition)
    so, so_d = societies(data)
    ca = cascs(data)
    segs = {"Charities": ch, "CICs": ci, "Societies": so, "CASCs": ca}
    anchors = {"Charities": ch_d, "CICs": ci_d, "Societies": so_d, "CASCs": today}
    scopes = ["england", "teesvalley"] if a.scope == "both" else \
             (["england", "northeast", "teesvalley"] if a.scope == "all" else ["england"])
    res = {"generated": today, "population_source": "ONS mid-2025 (Nomis NM_2002_1)",
           "anchors": anchors, "basis": "placed-only; registered-office postcode -> ONSPD country/LAD",
           "scopes": {}}
    for sc in scopes:
        by = {k: count(v, ctry, lad, sc) for k, v in segs.items()}
        tot = sum(by.values())
        blk = {"active_by_segment": by, "active_total": tot}
        if sc == "england":
            blk["population_mid2025"] = ENGLAND_POP_MID2025
            blk["density_per_10k"] = round(tot / ENGLAND_POP_MID2025 * 10000, 2)
        res["scopes"][sc] = blk
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False))
        print("wrote", a.out)
    else:
        print(json.dumps(res, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
