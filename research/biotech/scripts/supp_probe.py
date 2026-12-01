"""Probe Europe PMC supplementaryFiles availability for a sample of corpus papers.

Usage: python -I supp_probe.py <raw_dir> <n>
Writes <raw_dir>/supp_probe.json: per paper, HTTP status, zip size, number of entries,
total bytes, and extensions. Does NOT unpack archives.
"""
import json, os, sys, time, urllib.request, zipfile, io

UA = {"User-Agent": "paper-structure-research/0.1 (generic research client)"}
URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/{}/supplementaryFiles"


def main(raw, n):
    hits = json.load(open(os.path.join(raw, "search_results.json"), encoding="utf-8"))
    ids = [h.get("ppr_id") or h["pmcid"] for h in hits]
    ids = [i for i in ids if os.path.exists(os.path.join(raw, "xml", f"{i}.xml"))][:int(n)]
    out = {}
    for pid in ids:
        rec = {}
        try:
            with urllib.request.urlopen(urllib.request.Request(URL.format(pid), headers=UA), timeout=120) as r:
                data = r.read()
            rec["status"] = 200
            rec["bytes"] = len(data)
            try:
                z = zipfile.ZipFile(io.BytesIO(data))
                infos = z.infolist()
                rec["entries"] = len(infos)
                rec["total_uncompressed"] = sum(i.file_size for i in infos)
                rec["nonempty"] = sum(1 for i in infos if i.file_size > 0)
                exts = {}
                for i in infos:
                    e = i.filename.rsplit(".", 1)[-1].lower() if "." in i.filename else "noext"
                    exts[e] = exts.get(e, 0) + 1
                rec["exts"] = exts
            except Exception as e:
                rec["zip_error"] = str(e)[:120]
        except Exception as e:
            rec["status"] = str(e)[:120]
        out[pid] = rec
        time.sleep(0.4)
    json.dump(out, open(os.path.join(raw, "supp_probe.json"), "w"), indent=1)
    ok = [v for v in out.values() if v.get("status") == 200]
    usable = [v for v in ok if v.get("nonempty", 0) > 0]
    print(f"probed {len(out)} | http200 {len(ok)} | with >=1 non-empty file {len(usable)}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
