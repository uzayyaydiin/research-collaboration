import json
import re
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import quote
from urllib.error import HTTPError

ORCID = "0009-0004-7216-030X"

def get(url):
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "ResearchCollaboration/1.0"})
    with urlopen(request, timeout=60) as response:
        return json.load(response)

def norm(value):
    return re.sub(r"\W+", " ", value.casefold()).strip()

record = get(f"https://pub.orcid.org/v3.0/{ORCID}/works")
dois = set()
for group in record.get("group", []):
    for item in group.get("external-ids", {}).get("external-id", []):
        if item.get("external-id-type", "").lower() == "doi" and item.get("external-id-relationship") == "self":
            dois.add(item["external-id-value"].lower().removeprefix("https://doi.org/"))
works = []
for doi in sorted(dois):
    try:
        works.append(get("https://api.crossref.org/works/" + quote(doi, safe=""))["message"])
    except HTTPError as exc:
        if exc.code != 404:
            raise
        try:
            meta = get("https://api.datacite.org/dois/" + quote(doi, safe=""))["data"]["attributes"]
            authors = []
            for c in meta.get("creators", []):
                given, family = c.get("givenName") or "", c.get("familyName") or ""
                if not given and not family:
                    parts = c.get("name", "").split(",", 1)
                    if len(parts) == 2:
                        family, given = [p.strip() for p in parts]
                    else:
                        given, _, family = c.get("name", "").partition(" ")
                ids = c.get("nameIdentifiers") or []
                orcid = next((i.get("nameIdentifier", "") for i in ids if i.get("nameIdentifierScheme", "").upper() == "ORCID"), "")
                aff = [{"name": i if isinstance(i, str) else i.get("name", "")} for i in c.get("affiliation", [])]
                authors.append({"given": given, "family": family, "ORCID": orcid, "affiliation": aff})
            works.append({"DOI": doi, "author": authors})
        except HTTPError as fallback:
            if fallback.code != 404:
                raise
            print("DOI unavailable in both registries:", doi)
    time.sleep(0.3)

def own(a):
    return a.get("ORCID", "").rstrip("/").endswith(ORCID) or (norm(a.get("given", "")) == "uzay" and norm(a.get("family", "")) in {"aydın", "aydin"})

def affiliations(a):
    return [i["name"].strip() for i in a.get("affiliation", []) if i.get("name")]

own_names = {norm(i) for w in works for a in w.get("author", []) if own(a) for i in affiliations(a)}
institutions = {}
coauthors = set()
matched = 0
for w in works:
    authors = w.get("author", [])
    if not any(own(a) for a in authors):
        continue
    matched += 1
    for a in authors:
        if own(a):
            continue
        identity = norm(a.get("given", "") + " " + a.get("family", ""))
        if identity:
            coauthors.add(identity)
        for name in affiliations(a):
            key = norm(name)
            if key in own_names:
                continue
            entry = institutions.setdefault(key, {"name": name, "country": None, "works": set()})
            entry["works"].add(w["DOI"])
rows = [dict(v, works=len(v["works"])) for v in institutions.values()]
rows.sort(key=lambda x: (-x["works"], x["name"]))
data = {"institutions": rows, "countries": None, "coauthors": len(coauthors), "publications": matched, "updated": datetime.now(timezone.utc).isoformat(), "source": "ORCID + Crossref + DataCite", "doi_count": len(dois)}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
