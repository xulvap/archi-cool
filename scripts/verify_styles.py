#!/usr/bin/env python3
"""
Cross-checks data.json's 241 `styles` classifications against Wikidata's
P149 ("architectural style") property — a real, directly-tagged property,
not a guess — via one batched SPARQL query keyed on the Mérimée ID (P380),
same technique as verify_places.py and wikidata/build.py's own STYLE_QIDS
mapping.

Also fetches P31 (instance of) so genuinely new/unrecognised style QIDs
that show up can be identified by what kind of building they're attached
to, in case they're worth adding as a new category rather than dismissed
as noise.

Read-only — never writes to data.json. Prints a report and saves it to
verify_styles_report.txt.

Usage: python3 scripts/verify_styles.py
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
DATA_PATH = HERE.parent / "data" / "data.json"
REPORT_PATH = HERE.parent / "verify_styles_report.txt"

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
UA = "archi-cool-data-audit/1.0 (https://github.com/xulvap/archi-cool)"

# Same mapping as wikidata/build.py — the QIDs already known to correspond to
# one of our 4 taxonomy labels.
STYLE_QIDS = {
    "Q245188": "Modernisme",
    "Q12720942": "Art Déco",
    "Q994776": "Brutalisme",
    "Q595448": "Post-modernisme",
}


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


def fetch_styles_batch(refs):
    values = " ".join(f'"{r}"' for r in refs)
    query = f"""
    SELECT ?ref ?style ?styleLabel ?type ?typeLabel WHERE {{
      VALUES ?ref {{ {values} }}
      ?item wdt:P380 ?ref .
      OPTIONAL {{ ?item wdt:P149 ?style . }}
      OPTIONAL {{ ?item wdt:P31 ?type . }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "fr,en". }}
    }}
    """
    data = run_sparql(query)
    if not data:
        return {}
    out = {}
    for row in data["results"]["bindings"]:
        ref = row["ref"]["value"]
        entry = out.setdefault(ref, {"styles": set(), "types": set()})
        if "style" in row:
            qid = row["style"]["value"].rsplit("/", 1)[-1]
            label = row.get("styleLabel", {}).get("value", qid)
            entry["styles"].add((qid, label))
        if "type" in row:
            qid = row["type"]["value"].rsplit("/", 1)[-1]
            label = row.get("typeLabel", {}).get("value", qid)
            entry["types"].add((qid, label))
    return out


def fetch_all_styles(refs, batch_size=50):
    out = {}
    n_batches = -(-len(refs) // batch_size)
    for i in range(0, len(refs), batch_size):
        batch = refs[i : i + batch_size]
        print(f"  requête {i // batch_size + 1}/{n_batches} ({len(batch)} refs)...")
        for attempt in range(2):  # one retry — the shared public endpoint 502'd transiently
            try:                  # on this exact batch size once already; a bare "skip on
                out.update(fetch_styles_batch(batch))  # failure" silently underreports refs
                break                                   # as "no Wikidata data" when really the
            except Exception as e:                      # query just never got answered.
                if attempt == 0:
                    print(f"  (lot {i // batch_size + 1} échoué : {e} — nouvel essai...)")
                    time.sleep(5)
                else:
                    print(f"  (lot {i // batch_size + 1} échoué deux fois : {e} — abandon pour ce lot)")
        time.sleep(1)
    return out


def main():
    places = json.load(open(DATA_PATH, encoding="utf-8"))
    print(f"{len(places)} lieux à vérifier\n")

    refs = [p["ref"] for p in places]
    wd = fetch_all_styles(refs)
    print(f"\n{len(wd)}/{len(refs)} refs trouvées sur Wikidata (avec ou sans style)\n")

    confirmed, extra, disagree, no_wd_style, unmapped_qids = [], [], [], [], Counter()
    unmapped_examples = {}

    for p in places:
        entry = wd.get(p["ref"])
        ours = set(p["styles"])
        if not entry or not entry["styles"]:
            no_wd_style.append(p)
            continue

        mapped = {STYLE_QIDS[qid] for qid, _ in entry["styles"] if qid in STYLE_QIDS}
        unknown = [(qid, label) for qid, label in entry["styles"] if qid not in STYLE_QIDS]
        for qid, label in unknown:
            unmapped_qids[(qid, label)] += 1
            unmapped_examples.setdefault((qid, label), []).append(f"{p['ref']} {p['nom']}")

        if not mapped and not unknown:
            no_wd_style.append(p)
        elif mapped == ours:
            confirmed.append(p)
        elif mapped and mapped <= ours:
            confirmed.append(p)  # Wikidata's known styles are a subset of ours — fine
        elif mapped and not (mapped & ours):
            disagree.append((p, mapped, unknown))
        elif mapped - ours:
            extra.append((p, mapped, unknown))
        elif unknown and not mapped:
            # Only unrecognised style QIDs, no taxonomy overlap either way — worth a look.
            extra.append((p, mapped, unknown))

    lines = []
    lines.append(f"Vérification des styles — {len(places)} lieux, {len(wd)} trouvés sur Wikidata\n")
    lines.append(f"Confirmés (Wikidata P149 concorde ou n'ajoute rien) : {len(confirmed)}")
    lines.append(f"Sans donnée de style Wikidata (P149 absent) : {len(no_wd_style)}")
    lines.append(f"Wikidata suggère un style EN PLUS : {len(extra)}")
    lines.append(f"Wikidata en DÉSACCORD (aucun style en commun) : {len(disagree)}\n")

    if disagree:
        lines.append("=== DÉSACCORD — à vérifier en priorité ===\n")
        for p, mapped, unknown in disagree:
            lines.append(f"[{p['ref']}] {p['nom']}")
            lines.append(f"    data.json: {p['styles']}")
            if mapped:
                lines.append(f"    Wikidata (connu): {sorted(mapped)}")
            if unknown:
                lines.append(f"    Wikidata (QID non mappé): {unknown}")
            lines.append("")

    if extra:
        lines.append("=== Wikidata suggère un style supplémentaire ===\n")
        for p, mapped, unknown in extra:
            lines.append(f"[{p['ref']}] {p['nom']}")
            lines.append(f"    data.json: {p['styles']}")
            if mapped:
                lines.append(f"    Wikidata (connu, en plus): {sorted(mapped - set(p['styles']))}")
            if unknown:
                lines.append(f"    Wikidata (QID non mappé): {unknown}")
            lines.append("")

    if unmapped_qids:
        lines.append("=== QID de style Wikidata non reconnus (candidats à un nouveau genre ?) ===\n")
        for (qid, label), count in unmapped_qids.most_common():
            lines.append(f"  {label} ({qid}) — {count} lieu(x)")
            for ex in unmapped_examples[(qid, label)][:5]:
                lines.append(f"      ex: {ex}")
        lines.append("")

    report = "\n".join(lines)
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nRapport complet écrit dans {REPORT_PATH}")


if __name__ == "__main__":
    main()
