#!/usr/bin/env python3
"""
Audits data.json's 241 places against two independent sources — never the
Ministry (POP/Mérimée) site itself, since that's exactly the source whose
own data-entry errors we're trying to catch:

1. BAN (Base Adresse Nationale, api-adresse.data.gouv.fr) reverse-geocoding:
   for each place's lat/lon, asks "what's actually here?" and compares the
   real commune/postcode/street against what's recorded. Catches wrong
   coordinates, commune mismatches, and cases where the recorded address
   doesn't match what's really at that point.

2. Wikidata: one batched SPARQL query (not 241 individual ones) pulling
   every Wikidata item whose Mérimée ID (P380) matches one of our refs,
   comparing its label and inception date against our nom_officiel/annee,
   and its coordinates (P625) against ours via haversine distance.

Read-only — never writes to data.json. Prints a flagged-items report to
stdout and saves the same to verify_report.txt.

Usage: python3 scripts/verify_places.py
"""
import json
import math
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
DATA_PATH = HERE.parent / "data" / "data.json"
REPORT_PATH = HERE.parent / "verify_report.txt"

BAN_REVERSE = "https://api-adresse.data.gouv.fr/reverse/?lon={lon}&lat={lat}"
SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
UA = "archi-cool-data-audit/1.0 (https://github.com/xulvap/archi-cool)"


def norm(s):
    if not s:
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9 ]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def word_overlap(a, b):
    wa, wb = set(norm(a).split()), set(norm(b).split())
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / min(len(wa), len(wb))


def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


def ban_reverse(lat, lon, retries=3):
    url = BAN_REVERSE.format(lat=lat, lon=lon)
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.load(resp)
            features = data.get("features") or []
            return features[0]["properties"] if features else None
        except (OSError, KeyError, IndexError, json.JSONDecodeError):
            if attempt < retries - 1:
                time.sleep(2)
                continue
            return None


def run_sparql(query, max_retries=5):
    url = SPARQL_ENDPOINT + "?" + urllib.parse.urlencode({"query": query})
    req = urllib.request.Request(url, headers={"Accept": "application/sparql-results+json", "User-Agent": UA})
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < max_retries - 1:
                wait = int(e.headers.get("Retry-After", 10)) if e.headers else 10
                print(f"  (429, on attend {wait}s...)")
                time.sleep(wait)
                continue
            raise
        except OSError:
            if attempt < max_retries - 1:
                time.sleep(5)
                continue
            return None


def fetch_wikidata_batch(refs):
    values = " ".join(f'"{r}"' for r in refs)
    # wdt:P625 (simple/truthy coordinate value, "Point(lon lat)") instead of the full
    # statement-node path (p:P625/psv:P625/...) — the first attempt used that fuller form to
    # get precision info we don't actually need, and it was heavy enough (combined with a
    # 241-ref VALUES list) that the public endpoint 502'd rather than answering.
    query = f"""
    SELECT ?ref ?itemLabel ?coord ?inception WHERE {{
      VALUES ?ref {{ {values} }}
      ?item wdt:P380 ?ref .
      OPTIONAL {{ ?item wdt:P625 ?coord . }}
      OPTIONAL {{ ?item wdt:P571 ?inception . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
    }}
    """
    data = run_sparql(query)
    if not data:
        return {}
    out = {}
    for row in data["results"]["bindings"]:
        ref = row["ref"]["value"]
        label = row.get("itemLabel", {}).get("value")
        coord = row.get("coord", {}).get("value")  # "Point(lon lat)"
        inception = row.get("inception", {}).get("value")
        lat = lon = None
        if coord:
            m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", coord)
            if m:
                lon, lat = float(m.group(1)), float(m.group(2))
        year = None
        if inception:
            m = re.match(r"(-?\d+)-", inception)
            if m:
                year = int(m.group(1))
        # A ref can map to >1 Wikidata item (rare); keep all, compare against the closest later.
        out.setdefault(ref, []).append({"label": label, "lat": lat, "lon": lon, "year": year})
    return out


def write_report(flags, total, note=""):
    # Called after each pass, not just at the end — Pass 2 hitting the shared Wikidata endpoint
    # is the least reliable step here, and losing Pass 1's already-computed results to a Pass 2
    # crash (exactly what happened on the first run) would mean redoing 241 BAN calls for
    # nothing. Overwriting the same path each time keeps only the latest, most complete version.
    ordered = sorted(flags, key=lambda f: -len(f[2]))
    lines = [f"Audit de data.json — {total} lieux vérifiés{note}",
             f"{len(ordered)} lieu(x) avec au moins un signalement à relire\n"]
    for ref, nom, issues in ordered:
        lines.append(f"[{ref}] {nom}")
        for issue in issues:
            lines.append(f"    - {issue}")
        lines.append("")
    report = "\n".join(lines)
    REPORT_PATH.write_text(report, encoding="utf-8")
    return report


def fetch_wikidata(refs, batch_size=50):
    # Smaller batches, one query each, with a pause between — a single 241-ref query is heavy
    # enough to 502 the shared public endpoint (found the hard way on the first run).
    out = {}
    for i in range(0, len(refs), batch_size):
        batch = refs[i : i + batch_size]
        print(f"  requête Wikidata {i // batch_size + 1}/{-(-len(refs) // batch_size)} ({len(batch)} refs)...")
        try:
            out.update(fetch_wikidata_batch(batch))
        except Exception as e:
            print(f"  (lot {i // batch_size + 1} échoué : {e} — passage au suivant)")
        time.sleep(1)
    return out


def main():
    places = json.load(open(DATA_PATH, encoding="utf-8"))
    print(f"{len(places)} lieux à vérifier\n")

    flags = []  # list of (ref, nom, [issues])

    # --- Pass 1: BAN reverse geocoding ---
    print("Pass 1/2 : géocodage inverse (BAN)...")
    for i, p in enumerate(places):
        issues = []
        if p.get("lat") is None:
            issues.append("pas de coordonnées")
        else:
            props = ban_reverse(p["lat"], p["lon"])
            if not props:
                issues.append("BAN: aucun résultat au point donné (coordonnées possiblement fausses)")
            else:
                ban_city = props.get("city", "")
                ban_postcode = props.get("postcode", "")
                ban_type = props.get("type", "")
                ban_name = props.get("name", "")
                ban_score = props.get("score", 0)

                if p.get("commune") and norm(ban_city) != norm(p["commune"]):
                    issues.append(f'commune: BAN dit "{ban_city}", data.json dit "{p["commune"]}"')
                if p.get("code_postal") and ban_postcode and ban_postcode != p["code_postal"]:
                    issues.append(f'code_postal: BAN dit "{ban_postcode}", data.json dit "{p["code_postal"]}"')
                if p.get("adresse") and ban_type in ("housenumber", "street"):
                    overlap = word_overlap(ban_name, p["adresse"])
                    if overlap < 0.34:
                        issues.append(f'adresse: BAN dit "{ban_name}" à ce point, data.json dit "{p["adresse"]}"')
                if p.get("precision_coord") == "exact" and ban_type not in ("housenumber", "street") and ban_score and ban_score < 0.5:
                    issues.append(f"précision: marquée 'exact' mais BAN ne trouve qu'un point de type '{ban_type}' (score {ban_score:.2f}) à cet endroit")
        if issues:
            flags.append((p["ref"], p["nom"], issues))
        if (i + 1) % 50 == 0:
            print(f"  {i + 1}/{len(places)} traités...")
        time.sleep(0.08)

    print(f"Pass 1 terminée : {len(flags)} lieux avec au moins un signalement BAN\n")
    write_report(flags, len(places), note=" (pass 1/2 seule — Wikidata pas encore tenté)")
    print(f"(checkpoint écrit dans {REPORT_PATH})\n")

    # --- Pass 2: Wikidata cross-check (batched queries) ---
    print("Pass 2/2 : recoupement Wikidata...")
    refs = [p["ref"] for p in places]
    try:
        wd_by_ref = fetch_wikidata(refs)
    except Exception as e:
        print(f"Pass 2 a échoué entièrement ({e}) — rapport gardé tel quel (pass 1 uniquement).")
        wd_by_ref = {}
    print(f"  {len(wd_by_ref)}/{len(refs)} refs trouvées sur Wikidata\n")

    wd_flag_count = 0
    for p in places:
        candidates = wd_by_ref.get(p["ref"])
        if not candidates:
            continue
        # If several Wikidata items share this ref (shouldn't happen often), compare against
        # whichever is geographically closest to avoid false positives from a bad match.
        best = candidates[0]
        if len(candidates) > 1 and p.get("lat") is not None:
            with_coords = [c for c in candidates if c["lat"] is not None]
            if with_coords:
                best = min(with_coords, key=lambda c: haversine(p["lat"], p["lon"], c["lat"], c["lon"]))

        issues = []
        if best["label"] and word_overlap(best["label"], p.get("nom_officiel") or p["nom"]) < 0.34:
            issues.append(f'nom: Wikidata dit "{best["label"]}", data.json dit "{p.get("nom_officiel") or p["nom"]}"')
        if best["lat"] is not None and p.get("lat") is not None:
            dist = haversine(p["lat"], p["lon"], best["lat"], best["lon"])
            if dist > 500:
                issues.append(f"coordonnées: Wikidata situe ce lieu à {dist / 1000:.1f} km de la position dans data.json")
        if best["year"] and p.get("annee") and abs(best["year"] - p["annee"]) > 15:
            issues.append(f'date: Wikidata dit {best["year"]}, data.json dit {p["annee"]}')

        if issues:
            wd_flag_count += 1
            # Merge into an existing flag entry for this ref if Pass 1 already flagged it.
            existing = next((f for f in flags if f[0] == p["ref"]), None)
            if existing:
                existing[2].extend(issues)
            else:
                flags.append((p["ref"], p["nom"], issues))

    print(f"Pass 2 terminée : {wd_flag_count} lieux avec au moins un signalement Wikidata\n")

    report = write_report(flags, len(places))
    print(report)
    print(f"\nRapport complet écrit dans {REPORT_PATH}")


if __name__ == "__main__":
    main()
