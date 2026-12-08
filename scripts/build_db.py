#!/usr/bin/env python3
"""Baut MediCheck/medis.js aus den Swissmedic Open Government Data (OGD.zip).

Quelle: Swissmedic, «Daten von Human- und Tierarzneimitteln», opendata.swiss
(Nutzungsbedingung: Open use). Aufruf:  python3 scripts/build_db.py <ordner-mit-OGD-XML>
"""
import collections, json, re, sys, unicodedata, xml.etree.ElementTree as ET
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "data/ogd")
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "MediCheck" / "medis.js"
HTML = ROOT / "MediCheck" / "index.html"

def rows(name, tag):
    for _, el in ET.iterparse(SRC / name):
        if el.tag == tag:
            yield {c.tag: (c.text or "").strip() for c in el}
            el.clear()

def norm(s):
    s = s.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = unicodedata.normalize("NFD", s)
    return re.sub(r"[^a-z]", "", s)

# ---------- Kernliste (kuratierte Wirkstoffe mit Interaktionsregeln) aus index.html ----------
raw = re.search(r"const RAW=`(.*?)`;", HTML.read_text(encoding="utf-8"), re.S).group(1)
CORE = []
for line in raw.strip().split("\n"):
    f = line.split("|")
    CORE.append({"id": f[0], "n": f[1], "atc": f[3], "tags": f[6].split()})
CORE_BY = {c["id"]: c for c in CORE}

STEMS = {  # lateinische Stoffnamen (normalisiert), mit denen ein Stoff beginnt
    "aspirin": ["acidumacetylsalicylicum", "acetylsalicyl"],
    "ferrous-sulfate": ["ferr"],
    "calcium-carbonate": ["calciicarbonas", "calciiphosphas", "calciicitras", "calciilactas", "calciigluconas"],
    "magnesium-oxide": ["magnesii"],
    "potassium-chloride": ["kaliichlorid", "kaliicitras", "kaliihydrogenocarbonas", "kaliumchlorid"],
    "antacid": ["algeldrat", "aluminii", "magaldrat", "hydrotalcit"],
    "insulin-glargine": ["insulinumglargin", "insulinglargin"],
    "insulin-aspart": ["insulinumaspart", "insulinaspart"],
    "ethinyl-estradiol-levonorgestrel": ["ethinylestradiol", "levonorgestrel"],
    "sacubitril-valsartan": ["sacubitril"],
    "sulfamethoxazole-trimethoprim": ["sulfamethoxazol", "trimethoprim"],
    "nirmatrelvir-ritonavir": ["nirmatrelvir", "ritonavir"],
    "amoxicillin-clavulanate": [],
    "levodopa": ["levodopa"],
    "st-johns-wort": ["hyperici", "hypericum"],
    "valproic-acid": ["acidumvalproicum", "valpro", "natriivalproas"],
    "mefenamic-acid": ["acidummefenamicum", "mefenam"],
    "lithium": ["lithii", "lithium"],
    "isosorbide-mononitrate": ["isosorbidimononitr", "isosorbidmononitr"],
    "nitroglycerin": ["nitroglycerin", "glyceroltrinitr", "glycerolitrinitr"],
    "grapefruit": [], "ethanol": [],
}
STEM_LIST = []
for c in CORE:
    st = STEMS.get(c["id"])
    if st is None:
        base = re.split(r"[ /(]", c["n"])[0]
        st = [norm(base)]
    for s in st:
        if s:
            STEM_LIST.append((s, c["id"]))
STEM_LIST.sort(key=lambda x: -len(x[0]))

def match_core(latin):
    n = norm(latin)
    n2 = n[6:] if n.startswith("acidum") else n
    for s, cid in STEM_LIST:
        if n.startswith(s) or n2.startswith(s):
            return cid
    return None

# ATC-Klassen -> Tags, wenn kein Wirkstoff der Kernliste erkannt wurde
ATC_TAGS = [
    ("C10AA", "statin 3A4s"), ("M01A", "nsaid"), ("N06AB", "sero ssri"), ("N06AX", "sero"),
    ("N06AA", "sero cns"), ("N02A", "opioid cns"), ("N07BC", "opioid cns"),
    ("N05BA", "cns benzo"), ("N05CD", "cns benzo"), ("N05CF", "cns benzo"), ("N05C", "cns"),
    ("N03AE", "cns benzo"), ("N03AX12", "gaba cns"), ("N03AX16", "gaba cns"),
    ("C09A", "raas acei"), ("C09B", "raas acei"), ("C09C", "raas"), ("C09D", "raas"),
    ("C07", "bb brady"), ("B01AA", "anticoag vka"), ("B01AF", "anticoag doac"), ("B01AE", "anticoag doac"),
    ("B01AB", "anticoag"), ("B01AC", "antipl"), ("A02BC", "ppi"), ("J01MA", "QT chel fq vkai_m"),
    ("J01AA", "chel vkai_m"), ("J01FA", "vkai_m"), ("J01", "vkai_m"), ("N05A", "dant cns"),
    ("N04B", "da"), ("C03DA", "ksp"), ("C03C", "loop diur hypoK"), ("C03A", "thz diur hypoK"),
    ("C03B", "thz diur hypoK"), ("A10BB", "su"), ("A10A", "ins"), ("A10BJ", "glp1"), ("A10BK", "sglt"),
    ("H02AB", "ster"), ("G03A", "ocp crit"), ("G03C", "est"), ("A12BA", "kplus"), ("A12AA", "polyv"),
    ("A12CC", "polyv"), ("B03AA", "polyv"), ("A02AD", "polyv"), ("M05BA", "chel"), ("N02CC", "sero"),
    ("N04BD", "maob"), ("G04BE03", "pde5 3A4s"), ("G04BE08", "pde5 3A4s"), ("G04BE09", "pde5 3A4s"),
    ("G04BE10", "pde5 3A4s"), ("C01DA", "nitrate"), ("C01BD", "QT brady"), ("L04AD", "immun crit 3A4s"),
]
def atc_tags(atc):
    for p, t in ATC_TAGS:
        if atc.startswith(p):
            return t.split()
    return []

LOCAL_KW = ["creme", "salbe", "gel", "augen", "ohren", "nasen", "shampoo", "haut", "vaginal", "mundhoehle",
            "dental", "nagellack", "badezusatz", "pricktest", "provokationstest", "paste", "puder", "schaum",
            "zahn", "lutsch", "pastille", "mundspuel", "gurgel", "kit fuer ein radioaktives", "kutan", "rektalsalbe",
            "wundauflage", "lippen"]
def is_local(desc):
    d = desc.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    if "transdermal" in d or "zum einnehmen" in d:
        return False
    return any(k in d for k in LOCAL_KW)

KOMP = {"H", "HOS", "SCH", "SP", "GE", "A", "AKA", "KAO", "TC", "TI", "AY"}  # Homöopathie, Anthroposophie u. ä.

def form_of(desc, local):
    d = desc.lower()
    if local and any(k in d for k in ("creme", "salbe", "gel", "paste", "emulsion")):
        return "C"
    for kw, f in (("pflaster", "P"), ("kapsel", "K"), ("injektion", "I"), ("infusion", "I"), ("parenteral", "I"),
                  ("fertigpen", "I"), ("fertigspritze", "I"), ("spray", "S"), ("inhal", "S"), ("aerosol", "S"),
                  ("vernebler", "S"), ("gas", "S"), ("granulat", "G"), ("pulver", "G"), ("beutel", "G"), ("tee", "G"),
                  ("tablette", "T"), ("dragée", "T"), ("tropfen", "L"), ("lösung", "L"), ("sirup", "L"),
                  ("suspension", "L"), ("flüssigkeit", "L"), ("streukügelchen", "T"), ("suppositor", "T"),
                  ("gel", "C"), ("creme", "C"), ("salbe", "C")):
        if kw in d:
            return f
    return "C" if local else "T"

# ---------- Swissmedic-Tabellen laden ----------
udc = [u for u in rows("OGD-User-Defined-Codes.XML", "UDC") if u["SPRACH_CODE"] == "D"]
def udc_map(kind, field="BESCHREIBUNG_2"):
    return {u["CODE_VALUE"]: (u[field] or u["BESCHREIBUNG_1"] or u["BESCHREIBUNG_2"]) for u in udc if u["USER_DEFINED_CODE"] == kind}
DF = udc_map("DF")
IT = udc_map("IT_NO")
PU = udc_map("PACKAGE_UNIT", "BESCHREIBUNG_1")
TP = udc_map("TP_CODE", "BESCHREIBUNG_1")
ADR = {a["PARTNER_NR"]: a["FIRMENNAME"] for a in rows("OGD-Adressen.XML", "ADRESSEN")}
SYN = {}
for s in rows("OGD-Stoff-Synonyme.XML", "SYNONYME"):
    SYN.setdefault(s["STOFF_ID"], s["STOFFSYNONYM"])
stand = next(rows("OGD-Export-Datum.XML", "DATUM"))["EXPORT_DATUM"]

prae = [p for p in rows("OGD-Praeparate.XML", "PRAEPARAT")
        if p["VERWENDUNG"] == "HAM" and p["ZULASSUNGSSTATUS"] in ("Z", "B")]
keep = {p["ZULASSUNGSNUMMER"] for p in prae}

seqs = collections.defaultdict(list)
for s in rows("OGD-Sequenzen.XML", "SEQUENZ"):
    if s["ZULASSUNGSNUMMER"] in keep and s["ZULASSUNGSSTATUS"] in ("Z", "B"):
        seqs[s["ZULASSUNGSNUMMER"]].append(s)
live_seq = {(z, s["SEQUENZNUMMER"]) for z, l in seqs.items() for s in l}

subs = collections.defaultdict(dict)  # zul -> {stoff_id: latin}
for d in rows("OGD-Deklarationen.XML", "DEKLARATION"):
    if d["STOFFKATEGORIE"] == "WIRKS" and (d["ZULASSUNGSNUMMER"], d["SEQUENZNUMMER"]) in live_seq:
        subs[d["ZULASSUNGSNUMMER"]].setdefault(d["STOFF_ID"], SYN.get(d["STOFF_ID"], ""))

packs = collections.defaultdict(list)
for k in rows("OGD-Packungen.XML", "PACKUNG"):
    if (k["ZULASSUNGSNUMMER"], k["SEQUENZNUMMER"]) in live_seq and k["ZULASSUNGSSTATUS"] in ("Z", "B"):
        g = k["PACKUNGSGROESSE"].rstrip("0").rstrip(".") if "." in k["PACKUNGSGROESSE"] else k["PACKUNGSGROESSE"]
        packs[k["ZULASSUNGSNUMMER"]].append(f"{g} {PU.get(k['PACKUNGSEINHEIT'], k['PACKUNGSEINHEIT'])}".strip())

# ---------- Ausgabe ----------
inh, inh_idx = [], {}
out = []
stats = collections.Counter()
for p in sorted(prae, key=lambda x: x["PRAEPARATENAME"].lower()):
    z = p["ZULASSUNGSNUMMER"]
    who = ADR.get(p["ZULASSUNGSINHABERIN"], "")
    if who not in inh_idx:
        inh_idx[who] = len(inh); inh.append(who)
    desc = DF.get(p["ARZNEIFORM"], p["ARZNEIFORM"])
    local = is_local(desc)
    komp = p["HEILMITTEL_CODE"] in KOMP
    latin = sorted({v for v in subs[z].values() if v})
    core = []
    for l in latin:
        c = match_core(l)
        if c and c not in core:
            core.append(c)
    if not local and not core and p["ATC_CODE"]:
        for c in CORE:  # exakter ATC-Treffer (z. B. Salze)
            if c["atc"] == p["ATC_CODE"] and c["id"] not in core:
                core.append(c["id"])
    tags = set()
    if komp:
        core = []
    if not local and not komp:
        for c in core:
            tags.update(CORE_BY[c]["tags"])
        if not core:
            tags.update(atc_tags(p["ATC_CODE"]))
    src = "komp" if komp else "lokal" if local else ("wirkstoff" if core else ("klasse" if tags else "keine"))
    stats[src] += 1
    sn = [s["SEQUENZNAME"] for s in seqs[z]]
    pk = list(dict.fromkeys(packs[z]))
    out.append([
        z, p["PRAEPARATENAME"], p["ATC_CODE"], p["ABGABEKATEGORIE"], desc, inh_idx[who],
        p["ANWENDUNGSGEBIET"][:220], " · ".join(x[:1].upper() + x[1:] for x in latin[:12]),
        " ".join(core), " ".join(sorted(tags)), " · ".join(pk[:8]) + (f" · +{len(pk)-8}" if len(pk) > 8 else ""),
        p["ERSTZULASSUNGSDATUM"][:4], {"wirkstoff": 0, "lokal": 1, "klasse": 2, "keine": 3, "komp": 4}[src],
        TP.get(p["HEILMITTEL_CODE"], ""), p["IT_NUMMER"], form_of(desc, local),
        " · ".join(dict.fromkeys(sn))[:300] if len(sn) > 1 else "",
    ])

it_used = {}
for r in out:
    code = r[14]
    parts = code.split(".")
    if len(parts) >= 3:
        l2 = ".".join(parts[:2]) + "."
        it_used[l2] = IT.get(l2, l2)
        it_used[parts[0] + "."] = IT.get(parts[0] + ".", "")
data = {"stand": stand, "quelle": "Swissmedic OGD (opendata.swiss, Open use)", "inh": inh, "it": it_used,
        "f": ["zul", "name", "atc", "abgabe", "form", "inh", "anw", "wirkstoffe", "core", "tags", "packungen",
              "jahr", "wwquelle (0 Wirkstoff, 1 lokal, 2 ATC-Klasse, 3 keine, 4 Komplementär)", "typ", "it", "fm", "staerken"], "p": out}
js = "window.MEDIS=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n"
OUT.write_text(js, encoding="utf-8")
print(f"{len(out)} Präparate, Stand {stand}, {OUT.stat().st_size/1e6:.2f} MB", dict(stats))
