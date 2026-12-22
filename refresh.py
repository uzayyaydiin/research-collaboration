import json
import os
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.parse import urlencode

ORCID = "0009-0004-7216-030X"

def get(path, **params):
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    with urlopen("https://api.openalex.org/" + path + "?" + urlencode(params), timeout=60) as response:
        return json.load(response)

author = get("authors/https://orcid.org/" + ORCID)
aid = author["id"]
works = []
cursor = "*"
while cursor:
    page = get("works", filter="author.id:" + aid.rsplit("/", 1)[-1], cursor=cursor, per_page=100, select="id,authorships")
    works.extend(page["results"])
    cursor = page["meta"].get("next_cursor")
    if not page["results"]:
        break
own = {i["id"] for w in works for a in w["authorships"] if a["author"]["id"] == aid for i in a["institutions"]}
institutions = {}
coauthors = set()
for w in works:
    for a in w["authorships"]:
        other = a["author"]["id"]
        if other == aid:
            continue
        if other:
            coauthors.add(other)
        for i in a["institutions"]:
            if not i["id"] or i["id"] in own:
                continue
            entry = institutions.setdefault(i["id"], {"name": i["display_name"], "country": i.get("country_code"), "ror": i.get("ror"), "works": set()})
            entry["works"].add(w["id"])
rows = [dict(v, works=len(v["works"])) for v in institutions.values()]
rows.sort(key=lambda x: (-x["works"], x["name"]))
data = {"institutions": rows, "countries": len({r["country"] for r in rows if r["country"]}), "coauthors": len(coauthors), "publications": len(works), "updated": datetime.now(timezone.utc).isoformat()}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
