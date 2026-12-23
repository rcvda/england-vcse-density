# England VCSE-density benchmark

A like-for-like national benchmark for RCVDA's Tees Valley **State of the Sector** figure:
the number of active, based-in registered VCSE organisations per 10,000 people in England,
counted on exactly the same universe and basis as the Tees Valley count, so the Local
Evidence Dashboard can show Tees Valley VCSE density against a national line.

## Headline

**England: 36.57 active VCSE organisations per 10,000 people** (215,148 active organisations ÷ 58,834,812 people, ONS mid-2025).

For comparison, the Tees Valley boroughs run at roughly 21–25 per 10,000 — so Tees Valley
sits **well below** the England average, which is the evidence a funding bid needs.

| Segment | England active |
|---|--:|
| Charities | 159,456 |
| CICs | 41,238 |
| Societies | 8,111 |
| CASCs | 6,343 |
| **Total** | **215,148** |

## The universe (the same as Tees Valley State of the Sector)

Four registered segments, counted the same way as `rcvda/tees-valley-vcse-sector`:

- **Charities** — Charity Commission (England & Wales) `publicextract.charity`; main charities only (linked charities excluded); active = registration status *Registered*.
- **CICs** — Companies House `BasicCompanyData`; `CompanyCategory = Community Interest Company`; active = company status starts *Active*.
- **Societies** — FCA Mutuals Public Register `SocietyList`; active = society status starts *Registered*.
- **CASCs** — HMRC CASC register `CLUB-HISTORY`; active = on HMRC's latest list.

**Based-in** means the registered office is in England: each organisation is placed by its
registered-office postcode to ONS Postcode Directory country (`ctry`) — the same
registered-office basis as the Tees Valley figure.

## Placed-only basis (why)

An organisation with no postcode, or a postcode not in ONSPD, is **not** counted in any
geography. This is deliberate and is the most defensible choice for a benchmark: the Tees
Valley figure it is compared against is itself placed-only (the FTC pipeline can only put an
organisation in a borough if it can geocode it), so England and Tees Valley exclude
unplaceable organisations on the **same** basis — a like-for-like comparison with no
estimation step. The excluded counts are reported for transparency (`data/england-vcse-density.json`):
4,131 active charities (~2.4%), 57 societies, 405 CASCs. The ~2.4% unplaced rate applies to
England and Tees Valley alike, so it largely cancels in the comparison rather than biasing it.

## Validation — the method reproduces the live Tees Valley figure

Run at Tees Valley scope on the identical rules, the register-derived count reproduces the
published FTC State of the Sector figure (14/12/2026):

| Segment | Register-derived | FTC published |
|---|--:|--:|
| Charities | 1,038 | 1,042 |
| CICs | 382 | 382 |
| Societies | 102 | 103 |
| CASCs | 51 | 50 |
| **Total** | **1,573** | **1,577** |

The CIC count matches the independent FTC pipeline **exactly** (382 = 382); the overall
difference is −4 (−0.25%), within charity postcode-placement tolerance. The method is sound.

## Sources and dates

| Source | Edition |
|---|---|
| Charity Commission (England & Wales) `publicextract.charity` | 2026-11-25 |
| Companies House `BasicCompanyDataAsOneFile` | 2026-12-23 |
| FCA Mutuals Public Register `SocietyList` | 2026-11-26 |
| HMRC CASC register `CLUB-HISTORY` | current |
| ONS Postcode Directory (ONSPD) | August 2026 |
| England population (mid-2025, E92000001) | 58,834,812 — ONS Nomis NM_2002_1 |

This is a **live national count** from current register editions, so the reconstructed-history
caution that applies to the pre-2026 State of the Sector anchors does not apply here. It is a
dated run against committed editions; re-run against newer editions to refresh.

## Reproduce

```
python3 build_england_vcse_density.py \
  --data "<RCVDA - Documents>/Data" \
  --out  data/england-vcse-density.json \
  --scope both
```

`--scope both` also computes the Tees Valley reconciliation above. `--scope all` adds a North
East (statistical region, 12 LAs) line. Standard library only; no API keys.

## Licensing and authorship

- **Code** — MIT.
- **Data** (`data/`) — CC BY 4.0. The underlying register records are Crown copyright / Open Government Licence v3.0.

Author: Peter Neal (<https://orcid.org/0009-0005-8101-5785>). Publisher: Redcar & Cleveland Voluntary Development Agency (RCVDA).
