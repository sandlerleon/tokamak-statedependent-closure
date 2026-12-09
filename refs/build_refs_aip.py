# -*- coding: utf-8 -*-
"""References in AIP (Physics of Plasmas) style from Crossref: 'A. B. Author, C. Author, and D. Author, Phys. Plasmas 7, 969 (2000).'
More than ten authors -> the first ten authors, then et al. (journal requirement)  python build_refs_aip.py -> refs_aip.json"""
import json
import re
import urllib.request

DOIS = {
    "bosch1992": "10.1088/0029-5515/32/4/i07", "dimits2000": "10.1063/1.873896", "kotschenreuther1995": "10.1063/1.871261", "biglari1990": "10.1063/1.859529",
    "burrell1997": "10.1063/1.872367", "hahm1995": "10.1063/1.871313", "terry2000": "10.1103/revmodphys.72.109", "waltz1994": "10.1063/1.870934",
    "itoh1988": "10.1103/physrevlett.60.2276", "hinton1991": "10.1063/1.859866", "iter1999": "10.1088/0029-5515/39/12/302", "yushmanov1990": "10.1088/0029-5515/30/10/001",
    "troyon1984": "10.1088/0741-3335/26/1a/319", "greenwald2002": "10.1088/0741-3335/44/8/201", "paul2017": "10.1088/1741-4326/aa7fa4", "perona1990": "10.1109/34.56205",
    "germano1986": "10.1063/1.865649", "gks1972": "10.1090/s0025-5718-1972-0341888-3", "staebler2007": "10.1063/1.2436852", "kinsey2005": "10.1063/1.1920327", "mckee2001": "10.1088/0029-5515/41/9/312",
}
BOOKS = {
    "freidberg2014": "J. P. Freidberg, Ideal MHD (Cambridge University Press, Cambridge, 2014).",
    "wesson2011": "J. Wesson, Tokamaks, 4th ed. (Oxford University Press, Oxford, 2011).",
    "suli2003": "E. Süli and D. F. Mayers, An Introduction to Numerical Analysis (Cambridge University Press, Cambridge, 2003), Sec. 3.4.",
    "varga2000": "R. S. Varga, Matrix Iterative Analysis, 2nd ed. (Springer, Berlin, 2000).",
}
JOURNAL = {"Physics of Plasmas": "Phys. Plasmas", "Nuclear Fusion": "Nucl. Fusion", "Physics of Fluids B: Plasma Physics": "Phys. Fluids B", "Reviews of Modern Physics": "Rev. Mod. Phys.",
           "Physical Review Letters": "Phys. Rev. Lett.", "IEEE Transactions on Pattern Analysis and Machine Intelligence": "IEEE Trans. Pattern Anal. Mach. Intell.",
           "Plasma Physics and Controlled Fusion": "Plasma Phys. Control. Fusion", "The Physics of Fluids": "Phys. Fluids", "Mathematics of Computation": "Math. Comput."}


def initials(given):
    out = []
    for p in given.replace(".", ". ").split():
        out.append("-".join(q[0] + "." for q in p.split("-") if q) if "-" in p else p[0] + ".")
    return " ".join(out)


out = {}
for key, doi in DOIS.items():
    r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + doi, headers={"User-Agent": "refbuild/1.0"}), timeout=60))["message"]
    authors = [(a.get("family", ""), a.get("given", "")) for a in r.get("author", []) if a.get("family")]
    jr = JOURNAL.get((r.get("container-title") or [""])[0], (r.get("container-title") or [""])[0])
    vol, page = r.get("volume"), (r.get("page") or r.get("article-number") or "")
    page = page.split("-")[0]
    year = r["issued"]["date-parts"][0][0]
    if key == "iter1999":
        who = "ITER Physics Expert Group on Confinement and Transport, ITER Physics Expert Group on Confinement Modelling and Database, and ITER Physics Basis Editors"
    else:
        names = ["%s %s" % (initials(g), f) for f, g in authors]
        names = [n.replace("H. S. Bosch", "H.-S. Bosch").replace("S. I. Itoh", "S.-I. Itoh") for n in names]
        who = ", ".join(names[:10]) + " et al." if len(names) > 10 else (", ".join(names[:-1]) + ", and " + names[-1] if len(names) > 2 else " and ".join(names))
    out[key] = dict(doi=doi, text="%s, %s %s, %s (%d)." % (who, jr, vol, page, year))
    print(key, out[key]["text"])
for k, v in BOOKS.items():
    out[k] = dict(doi=None, text=v)
json.dump(out, open("refs_aip.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
