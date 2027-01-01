#!/usr/bin/env python3
"""Personendatenbank für die Kirchenbuch-Forschung rund um Caussade.

    python3 forschung/werkzeuge/personendb.py pruefen
    python3 forschung/werkzeuge/personendb.py bauen
    python3 forschung/werkzeuge/personendb.py suche "Etienne Prunet" [--jahr 1737] [--ort Caussade]

Quelle der Wahrheit sind die eintraege.yaml (was im Register steht) und
personen/personen.yaml (wer mit wem gleichgesetzt wird). Alles andere wird erzeugt.
"""
import argparse
import csv
import math
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from itertools import combinations, combinations_with_replacement
from pathlib import Path

import yaml

BASIS = Path(__file__).resolve().parent.parent
ERZEUGT = "<!-- Automatisch erzeugt von werkzeuge/personendb.py – nicht von Hand ändern. -->\n\n"

ARTEN = {
    "taufe": "Taufe", "begraebnis": "Begräbnis", "heirat": "Heirat", "tod": "Sterbefall (zivil)",
    "vertrag": "Vertrag", "aufgebot": "Aufgebot (zivil)", "nachricht": "Nachricht", "amtspersonen": "Amtspersonen",
}
PAARE_OHNE_TRAUUNG = ("verlobt", "unverheiratet")        # „fiancés“, „non mariés“
ROLLEN = {
    "kind": "Kind", "vater": "Vater", "mutter": "Mutter", "pate": "Pate", "patin": "Patin",
    "pate_vertreter": "Vertreter des Paten", "patin_vertreterin": "Vertreterin der Patin",
    "verstorben": "verstorben", "braeutigam": "Bräutigam", "braut": "Braut",
    "vater_braeutigam": "Vater des Bräutigams", "mutter_braeutigam": "Mutter des Bräutigams",
    "vater_braut": "Vater der Braut", "mutter_braut": "Mutter der Braut",
    "zeuge": "Zeuge/Zeugin", "unterzeichner": "unterschreibt mit", "priester": "Geistlicher",
    "beamter": "Beamter", "notar": "Notar", "hebamme": "Hebamme", "anzeigender": "zeigt den Tod an",
    "ehemann": "Ehemann", "ehefrau": "Ehefrau", "erwaehnt": "erwähnt",
}
SICHERHEITEN = ("sicher", "wahrscheinlich", "möglich")
PFLICHT_SEITE = ("id", "titel", "ort", "quellenart", "jahr", "status")
# Alter in Jahren (min, max), das eine Rolle zum Zeitpunkt des Eintrags voraussetzt.
ALTER_NACH_ROLLE = {
    "kind": (0, 1), "vater": (16, 75), "mutter": (15, 50), "pate": (7, 85), "patin": (7, 85),
    "pate_vertreter": (12, 85), "patin_vertreterin": (12, 85), "braeutigam": (15, 70), "braut": (13, 60),
    "vater_braeutigam": (32, 110), "mutter_braeutigam": (30, 110), "vater_braut": (32, 110),
    "mutter_braut": (30, 110), "priester": (24, 88), "beamter": (24, 85), "notar": (24, 85),
    "ehemann": (18, 110), "ehefrau": (15, 110),
}
ALTER_SONST = (14, 90)

# Berufsstatistik: ein Ort, dessen Register in diesen Jahren ohne Lücke gelesen ist.
BERUFE_AUS = ("Caussade", 1737, 1742)
BERUFSGRUPPEN = ("Adel", "Anrede „Sieur“ oder „Maître“", "Händler ohne diese Anrede", "Handwerker, Müller, Wirte, Fuhrleute",
                 "Bauern und Pächter", "Tagelöhner und Arbeiter", "ohne Angabe")
HANDEL = "marchand|trafiquant|négociant"
GEWERBE = {          # Teil des französischen Berufs -> Zweig des Handwerks
    "Stoffe und Kleidung": "tisserand|toilier|sarger|peigneur|tailleur(?! de pierre)|chapelier|teinturier|tapissier",
    "Holz und Bau": "charpentier|menuisier|maçon|tailleur de pierre|tonnelier|charron|faiseur de sabots",
    "Schuhe und Leder": "cordonnier|tanneur|sellier",
    "Lebensmittel und Gasthäuser": "meunier|boulanger|hôte|traiteur|masselier|presseur d'huile",
    "Metall": "forgeron|maréchal|serrurier|chaudronnier|épinglier",
    "Übrige": "",
}


# ---------------------------------------------------------------- Namensvergleich

def ohne_akzente(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


@lru_cache(maxsize=None)
def falten(name):
    """Kleinschreibung ohne Akzente, Anreden und Partikel."""
    n = ohne_akzente(str(name or "")).lower().replace("œ", "oe").replace("æ", "ae")
    n = re.sub(r"\bs(ain)?c?t[e.]?\b", "saint", n)
    n = re.sub(r"\b(de la|de|du|des|d|la|le|l)\b['’ ]*", " ", n)
    return re.sub(r"[^a-z]", "", n)


@lru_cache(maxsize=None)
def lautform(gefaltet):
    """Grobe Lautform für französisch-okzitanische Schreibungen des 18. Jahrhunderts."""
    n = gefaltet
    for alt, neu in (("ph", "f"), ("qu", "k"), ("ck", "k"), ("ch", "x"), ("lh", "l"), ("nh", "n"),
                     ("eau", "o"), ("au", "o"), ("ai", "e"), ("ei", "e"), ("ay", "e"), ("ey", "e"),
                     ("y", "i"), ("z", "s"), ("h", "")):
        n = n.replace(alt, neu)
    n = re.sub(r"c(?=[eiy])", "s", n).replace("c", "k")
    n = re.sub(r"(.)\1+", r"\1", n)
    while len(n) > 3 and n[-1] in "stdxe":
        n = n[:-1]
    return n


# Buchstaben, die in Kursivschriften des 18. Jahrhunderts leicht verwechselt werden.
_AEHNLICH = ("nu", "uv", "nv", "ij", "iy", "sf", "lt", "sl", "ce", "rv", "ao", "mn", "ct", "ei", "bl",
             "dl", "kr", "hk", "pq", "st", "sr", "gy", "sz", "rn", "ft", "fl", "ec", "ea", "xr", "td",
             "cx", "ae", "bh", "dt")
VERWECHSLUNG = {p for q in _AEHNLICH for p in (q, q[::-1])}
LIGATUR = {p for x, y in (("m", "in"), ("m", "ni"), ("m", "ui"), ("m", "rn"), ("w", "vv"), ("d", "cl"),
                          ("u", "ii"), ("n", "ii"), ("h", "li"), ("y", "ij")) for p in ((x, y), (y, x))}


@lru_cache(maxsize=None)
def _luecken(s):
    """Kosten für das Auslassen jedes einzelnen Buchstabens."""
    return [0.2 if i > 0 and c == s[i - 1]                      # Doppelbuchstabe
            else 0.35 if i == len(s) - 1 and c in "stxzde"      # stummer Auslaut
            else 0.5 if c == "h" else 1.0 for i, c in enumerate(s)]


def _partner():
    """Je Buchstabe zwei Mengen (als Bits): womit er für 0,45 vertauscht wird und welche Ligatur ihn halb verbraucht."""
    tausch, halb = {}, {}
    for x, y in VERWECHSLUNG:
        tausch[x] = tausch.get(x, 0) | 1 << ord(y)
    for x, y in LIGATUR:
        if len(x) == 1:
            for c in y:
                tausch[x] = tausch.get(x, 0) | 1 << ord(c)
                halb[c] = halb.get(c, 0) | 1 << ord(x)
    return tausch, halb


_TAUSCH, _HALB = _partner()


@lru_cache(maxsize=None)
def _profil(s):
    """Menge der Buchstaben als Bits, dazu je Buchstabe: eigenes Bit, billige Partner, halbe Ligaturen, Lücke."""
    menge = 0
    for c in s:
        menge |= 1 << ord(c)
    return menge, [(1 << ord(c), _TAUSCH.get(c, 0), _HALB.get(c, 0), k) for c, k in zip(s, _luecken(s))]


def _mindestens(a, b, grenze):
    """Ob der Abstand sicher über „grenze“ liegt: Buchstaben, die im anderen Wort fehlen, kosten immer etwas."""
    (ma, pa), (mb, pb) = _profil(a), _profil(b)
    for profil, menge in ((pa, mb), (pb, ma)):
        summe = 0.0
        for bit, tausch, halb, luecke in profil:
            if not bit & menge:
                kosten = 0.225 if halb & menge else 0.45 if tausch & menge else 1.0
                summe += kosten if kosten < luecke else luecke
        if summe > grenze + 1e-9:
            return True
    return False


@lru_cache(maxsize=None)
def abstand(a, b, grenze=math.inf):
    """Gewichteter Editierabstand: Lesefehler sind billig, echte Unterschiede teuer.

    Liegt er sicher über „grenze“, bricht die Rechnung ab und liefert unendlich.
    """
    if grenze < math.inf and _mindestens(a, b, grenze):
        return math.inf
    ka, kb = _luecken(a), _luecken(b)
    zeile = [0.0]
    for k in kb:
        zeile.append(zeile[-1] + k)
    davor = None                                # vorletzte Zeile, nur für Ligaturen
    for i, x in enumerate(a):
        neu = [zeile[0] + ka[i]]
        for j, y in enumerate(b):
            if x == y:
                tausch = 0.0
            elif x + y in VERWECHSLUNG:
                tausch = 0.45
            else:
                tausch = 1.0 if i or j else 1.4         # Anfangsbuchstaben sind meist verlässlich
            wert = min(zeile[j] + tausch, zeile[j + 1] + ka[i], neu[j] + kb[j])
            if j and (x, b[j - 1:j + 1]) in LIGATUR:
                wert = min(wert, zeile[j - 1] + 0.45)
            if i and (a[i - 1:i + 1], y) in LIGATUR:
                wert = min(wert, davor[j] + 0.45)
            neu.append(wert)
        davor, zeile = zeile, neu
        if min(zeile) > grenze and min(davor) > grenze:     # beide Zeilen, wegen der Ligaturen
            return math.inf
    return zeile[-1]


@lru_cache(maxsize=None)
def aehnlichkeit(a, b, ab=0.0):
    """0 = völlig verschieden, 1 = gleich. Werte unter „ab“ dürfen als 0 erscheinen."""
    fa, fb = falten(a), falten(b)
    if not fa or not fb:
        return 0.0
    if fa == fb:
        return 1.0
    def anteil(x, y):
        n = max(len(x), len(y))
        return 1 - abstand(x, y, (1 - ab) * n + 1e-9 if ab else math.inf) / n

    schrift = anteil(fa, fb)
    la, lb = lautform(fa), lautform(fb)
    laut = 0.96 * anteil(la, lb) if la and lb else 0.0
    return max(0.0, schrift, laut)


GLEICHER_NAME = 0.78        # ab dieser Ähnlichkeit können zwei Familiennamen derselbe sein


class Namen:
    """Gleichwertige Formen aus namen.yaml."""

    def __init__(self, daten):
        self.vor = self._index(daten.get("vornamen", []))
        self.nach = self._index(daten.get("nachnamen", []))

    @staticmethod
    def _index(gruppen):
        index = {}
        for nr, gruppe in enumerate(gruppen):
            for form in gruppe:
                index[falten(form)] = (nr, gruppe[0])
        return index

    def grundform(self, name, art):
        treffer = getattr(self, art).get(falten(name))
        return treffer[1] if treffer else name

    def nachname(self, a, b, ab=0.0):
        ga, gb = self.nach.get(falten(a)), self.nach.get(falten(b))
        if ga and gb and ga[0] == gb[0]:
            return 1.0 if falten(a) == falten(b) else 0.95
        return aehnlichkeit(a, b, ab)

    def vorname(self, a, b):
        """Vergleicht alle Teile; „Marie“ passt zu „Jeanne Marie“, aber schwächer als volle Gleichheit."""
        ta, tb = re.split(r"[\s-]+", str(a)), re.split(r"[\s-]+", str(b))   # auch „Jean-Jacques“
        ga, gb = self.vor.get(falten(" ".join(ta))), self.vor.get(falten(" ".join(tb)))
        if ga and gb and ga[0] == gb[0]:                    # „Marie-Anne“ und „Marianne“
            return 1.0

        def teil(x, y):
            if x.endswith(".") or y.endswith("."):          # Initiale
                return 0.6 if falten(x)[:1] == falten(y)[:1] else 0.0
            gx, gy = self.vor.get(falten(x)), self.vor.get(falten(y))
            if gx and gy:
                return 1.0 if gx[0] == gy[0] else 0.0       # beide bekannt: nur gleiche Gruppe zählt
            return aehnlichkeit(x, y)

        bester = max(teil(x, y) for x in ta for y in tb)
        return bester if len(ta) == len(tb) == 1 or falten(a) == falten(b) else min(bester, 0.85)


# ---------------------------------------------------------------- Daten laden

class Erwaehnung:
    def __init__(self, seite, eintrag, roh):
        self.seite, self.eintrag, self.roh = seite, eintrag, roh
        self.id = f"{seite['id']}-{eintrag['nr']}.{roh['nr']}"
        self.eintrag_id = f"{seite['id']}-{eintrag['nr']}"
        self.datum = eintrag["datum"]
        self.jahr = self.datum.year
        self.vn, self.nn = roh.get("vn"), roh.get("nn")
        self.rolle, self.g = roh["rolle"], roh.get("g")
        self.ort = roh.get("ort")
        self.beruf = roh.get("beruf")

    @property
    def norm(self):
        return " ".join(x for x in (self.vn, self.nn) if x) or self.roh["name"]

    def nachnamen(self):
        return [n for n in [self.nn, *self.roh.get("varianten", []), *self.roh.get("nn_alt", [])] if n]

    def geburt(self):
        """Frühestes und spätestes mögliches Geburtsjahr."""
        if self.roh.get("geburt"):              # von Hand gesetzt, z. B. aus dem Zusammenhang
            return tuple(self.roh["geburt"])
        ereignis = (self.eintrag.get("ereignis") or self.datum).year
        alter = self.roh.get("alter")
        if self.rolle == "kind":
            return ereignis, ereignis
        if alter is not None:
            spiel = 1 if alter < 5 else max(2, alter * 0.12)   # Altersangaben sind oft gerundet
            return math.floor(ereignis - alter - spiel), math.ceil(ereignis - alter + spiel)
        jung, alt = ALTER_NACH_ROLLE.get(self.rolle, ALTER_SONST)
        if str(self.roh.get("lebt", "")).endswith("nein"):
            alt = 130
        return self.jahr - alt, self.jahr - jung

    def tot_ab(self):
        """Jahr, ab dem die Person sicher tot ist (oder None)."""
        if self.rolle == "verstorben":
            return (self.eintrag.get("ereignis") or self.datum).year
        return self.jahr if self.roh.get("lebt") == "nein" else None

    def lebt_im(self):
        """Letztes Jahr, für das der Eintrag die Person lebend zeigt (oder None)."""
        if self.rolle == "verstorben":
            return None
        if str(self.roh.get("lebt", "")).endswith("nein"):
            return None
        handelnd = self.roh.get("unterschrift") or self.roh.get("lebt") == "ja" or self.rolle in (
            "kind", "pate", "patin", "pate_vertreter", "patin_vertreterin", "braeutigam", "braut", "zeuge",
            "unterzeichner", "priester", "beamter", "notar", "hebamme", "anzeigender")
        return self.jahr if handelnd else None

    def ortskern(self):
        """„Grifolet (Caussade)“ -> {grifolet, caussade}"""
        return {falten(t) for t in re.split(r"[()/]", self.ort or "") if falten(t)}


class Datenbank:
    def __init__(self, basis=BASIS):
        self.basis = Path(basis)
        self.namen = Namen(yaml.safe_load((self.basis / "personen/namen.yaml").read_text("utf-8")))
        self.seiten = []
        for pfad in sorted(self.basis.glob("*/**/eintraege.yaml")):
            daten = yaml.safe_load(pfad.read_text("utf-8"))
            daten["pfad"] = pfad.parent
            self.seiten.append(daten)
        self.seiten.sort(key=lambda s: (s["seite"].get("jahr", 0), str(s["seite"].get("id"))))
        self.erw = {}
        self.eintraege = {}
        self.doppelt = []
        for s in self.seiten:
            for e in s["eintraege"]:
                self.eintraege[f"{s['seite']['id']}-{e['nr']}"] = (s, e)
                for p in e.get("personen") or []:
                    erw = Erwaehnung(s["seite"], e, p)
                    if erw.id in self.erw:
                        self.doppelt.append(erw.id)
                    self.erw[erw.id] = erw
        roh = yaml.safe_load((self.basis / "personen/personen.yaml").read_text("utf-8"))
        self.personen = roh.get("personen") or {}
        self.ausschluss = {frozenset((x["a"], x["b"])): x["grund"] for x in roh.get("nicht_identisch") or []}
        self.vermutet = roh.get("vermutet") or []
        datei = self.basis / "personen/familien.yaml"
        self.familien = (yaml.safe_load(datei.read_text("utf-8")) or {}).get("familien") or [] if datei.exists() else []
        datei = self.basis / "kirchenbuecher/filme.yaml"
        self.filme = yaml.safe_load(datei.read_text("utf-8")) if datei.exists() else {}
        self.person_von = {}
        for key, p in self.personen.items():
            for z in p["erwaehnungen"]:
                self.person_von.setdefault(z["id"], key)
        self._haeufigkeit()
        self._beziehungen()

    # -- Beziehungen innerhalb eines Eintrags

    def _beziehungen(self):
        self.bez = []           # (von_id, art, zu_id, klasse)
        for eid, (_, e) in self.eintraege.items():
            if e["art"] == "amtspersonen":
                continue
            rolle = defaultdict(list)
            for p in e.get("personen") or []:
                rolle[p["rolle"]].append(f"{eid}.{p['nr']}")
            haupt = rolle["kind"] or rolle["verstorben"]

            # Mehrere Paare oder Zwillinge in einem Eintrag: „gruppe“ hält die Paten und Partner auseinander.
            gruppe = {f"{eid}.{p['nr']}": p.get("gruppe") for p in e.get("personen") or []}

            def verbinde(von, art, zu, klasse):
                self.bez.extend((v, art, z, klasse) for v in von for z in zu
                                if v != z and (gruppe[v] is None or gruppe[z] is None or gruppe[v] == gruppe[z]))

            verbinde(rolle["vater"], "Vater", haupt, "familie")
            verbinde(rolle["mutter"], "Mutter", haupt, "familie")
            paar = e.get("eltern") or "verheiratet"      # „fiancés“: verlobt, „non mariés“: unverheiratet
            verbinde(rolle["vater"], paar, rolle["mutter"], "ehe")
            verbinde(rolle["braeutigam"], "verheiratet", rolle["braut"], "ehe")
            for seite in ("braeutigam", "braut"):
                verbinde(rolle["vater_" + seite], "Vater", rolle[seite], "familie")
                verbinde(rolle["mutter_" + seite], "Mutter", rolle[seite], "familie")
                verbinde(rolle["vater_" + seite], "verheiratet", rolle["mutter_" + seite], "ehe")
            verbinde(rolle["ehemann"], "verheiratet", rolle["verstorben"], "ehe")
            verbinde(rolle["ehefrau"], "verheiratet", rolle["verstorben"], "ehe")
            verbinde(rolle["pate"], "Pate", rolle["kind"], "patenschaft")
            verbinde(rolle["patin"], "Patin", rolle["kind"], "patenschaft")
            verbinde(rolle["pate_vertreter"], "Pate in Vertretung", rolle["kind"], "patenschaft")
            verbinde(rolle["patin_vertreterin"], "Patin in Vertretung", rolle["kind"], "patenschaft")
            ausdruecklich = {b["von"] for b in e.get("beziehungen") or []}
            ziel = haupt or rolle["braeutigam"]
            for r, art in (("zeuge", "Zeuge"), ("unterzeichner", "unterschreibt mit"),
                           ("anzeigender", "zeigt den Tod an"), ("hebamme", "Hebamme"),
                           ("notar", "Notar"), ("priester", "Geistlicher")):
                verbinde([i for i in rolle[r] if int(i.rsplit(".", 1)[1]) not in ausdruecklich],
                         art, ziel, "zeugnis")
            for b in e.get("beziehungen") or []:
                self.bez.append((f"{eid}.{b['von']}", b["art"], f"{eid}.{b['zu']}", self._klasse(b["art"])))
        for v in self.vermutet:                 # Schlüsse über mehrere Einträge hinweg, aus personen.yaml
            if v["von"] in self.erw and v["zu"] in self.erw:
                self.bez.append((v["von"], v["art"], v["zu"], self._klasse(v["art"])))

    @staticmethod
    def _klasse(art):
        if re.search(r"onkel|tante|bruder|schw[aäei]|vetter|neffe|mutter|vater|verwandt|ehefrau|sohn|tochter", art.lower()):
            return "familie"
        return "hinweis" if art.startswith(("vertritt", "dieselbe")) else "beruf"

    def verwandte(self, eid):
        """Namen der Ehepartner, Eltern und Kinder einer Erwähnung: {art: [Erwaehnung]}"""
        if not hasattr(self, "_verw"):
            self._verw = defaultdict(lambda: defaultdict(list))
            for von, art, zu, _ in self.bez:
                if art in ("verheiratet", *PAARE_OHNE_TRAUUNG):
                    self._verw[von]["Ehepartner"].append(self.erw[zu])
                    self._verw[zu]["Ehepartner"].append(self.erw[von])
                elif art in ("Vater", "Mutter"):
                    self._verw[von]["Kind"].append(self.erw[zu])
                    self._verw[zu][art].append(self.erw[von])
        return self._verw[eid]

    # -- Namenshäufigkeit: ein seltener gemeinsamer Name wiegt mehr als „Jean“

    def _haeufigkeit(self):
        einmalig = {}
        for e in self.erw.values():
            einmalig.setdefault(self.person_von.get(e.id, e.id), e)
        self.f_vn, self.f_nn = Counter(), Counter()
        for e in einmalig.values():
            if e.vn:
                self.f_vn[falten(self.namen.grundform(re.split(r"[\s-]+", e.vn)[0], "vor"))] += 1
            if e.nn:
                self.f_nn[falten(self.namen.grundform(e.nn, "nach"))] += 1
        self.n_vn, self.n_nn = sum(self.f_vn.values()) or 1, sum(self.f_nn.values()) or 1

    def gewicht(self, name, art):
        zaehler, n = (self.f_vn, self.n_vn) if art == "vor" else (self.f_nn, self.n_nn)
        erster = re.split(r"[\s-]+", name)[0] if art == "vor" else name
        anteil = (zaehler[falten(self.namen.grundform(erster, art))] + 0.5) / (n + 1)
        # Familiennamen wie Cabos sind hier nur häufig, weil nach ihnen gesucht wird: Anteil bei 2 % deckeln.
        return math.log2(1 / min(0.5 if art == "vor" else 0.02, max(anteil, 1 / 200)))

    # -- Vergleich zweier Erwähnungen

    def vergleiche(self, a, b):
        """Liefert (Punkte, Gründe) oder None, wenn beide nicht dieselbe Person sein können."""
        if frozenset((a.id, b.id)) in self.ausschluss or a.eintrag_id == b.eintrag_id:
            return None
        if a.g and b.g and a.g != b.g:
            return None
        if not a.nn or not b.nn:
            return None
        s_nn, na, nb = max(((self.namen.nachname(x, y), x, y) for x in a.nachnamen() for y in b.nachnamen()),
                           key=lambda t: t[0])
        if s_nn < GLEICHER_NAME:
            return None
        punkte = self.gewicht(na, "nach") * (s_nn - 0.6) / 0.4
        gruende = [f"Nachname {na} = {nb}" if s_nn == 1 else f"Nachname {na} ~ {nb} ({s_nn:.0%})"]
        if a.vn and b.vn:                       # „Pierre“ allein sagt wenig, zusammen mit dem Nachnamen mehr
            s_vn = self.namen.vorname(a.vn, b.vn)
            if s_vn < 0.6:
                return None
            punkte += self.gewicht(a.vn, "vor") * s_vn
            gruende.append(f"Vorname {a.vn}" if falten(a.vn) == falten(b.vn) else f"Vorname {a.vn} ~ {b.vn}")
        else:
            punkte -= 2
            gruende.append("Vorname fehlt bei einem Eintrag")

        ga, gb = a.geburt(), b.geburt()
        von, bis = max(ga[0], gb[0]), min(ga[1], gb[1])
        if von > bis:
            return None
        for x, y in ((a, b), (b, a)):
            tot, lebt = x.tot_ab(), y.lebt_im()
            if tot is not None and lebt is not None and lebt > tot:
                return None
        gruende.append(f"Geburt möglich {von}–{bis}" if von != bis else f"Geburt {von}")
        spaeter = max(a.lebt_im() or 0, b.lebt_im() or 0)
        if spaeter and spaeter - bis > 65:
            punkte -= 1.5
            gruende.append(f"wäre {spaeter} mindestens {spaeter - bis} Jahre alt")

        if a.beruf and b.beruf:
            ba, bb = ({w for w in re.findall(r"[a-z]{4,}", ohne_akzente(x.beruf.split("(")[0]).lower())
                       if w not in ("maitre", "royal", "premier") and w != falten(x.ort)} for x in (a, b))
            if ba & bb:
                punkte += 2.5
                gruende.append("gleicher Beruf")
            else:
                punkte -= 1
                gruende.append("anderer Beruf")
        oa, ob = a.ortskern(), b.ortskern()
        if oa and ob:
            if oa & ob:
                punkte += 1
                gruende.append("gleicher Ort")
            else:
                punkte -= 0.5
                gruende.append("anderer Ort")
        ua, ub = a.roh.get("unterschrift"), b.roh.get("unterschrift")
        if ua and ub and ua != ub:
            punkte -= 1.5
            gruende.append("einer unterschreibt, der andere kann es nicht")
        if a.rolle == b.rolle == "zeuge":
            punkte += 1
            gruende.append("beide Male Zeuge")

        va, vb = self.verwandte(a.id), self.verwandte(b.id)
        for art in ("Ehepartner", "Vater", "Mutter"):
            paare = [(x, y) for x in va[art] for y in vb[art] if x.nn and y.nn and x.vn and y.vn]
            if not paare:
                continue
            x, y = max(paare, key=lambda p: self.namen.nachname(p[0].nn, p[1].nn) + self.namen.vorname(p[0].vn, p[1].vn))
            if self.namen.nachname(x.nn, y.nn) >= 0.8 and self.namen.vorname(x.vn, y.vn) >= 0.8:
                punkte += 0.8 * (self.gewicht(x.nn, "nach") + self.gewicht(x.vn, "vor"))
                gruende.append(f"{art} {x.norm} gleich")
            elif art == "Ehepartner":
                punkte -= 3                 # Wiederheirat bleibt möglich
                gruende.append("anderer Ehepartner")
            else:
                return None                 # andere Eltern, andere Person
        for x in (a, b):
            if x.roh.get("lesung") == "unsicher":
                punkte -= 0.5
                gruende.append(f"Lesung unsicher ({x.id})")
        return punkte, gruende

    @staticmethod
    def stufe(punkte):
        return "stark" if punkte >= 11 else "prüfenswert" if punkte >= 7.5 else "vage" if punkte >= 3.5 else None

    def kandidaten(self):
        """Noch nicht gleichgesetzte Paare, je Personenpaar nur der beste Treffer."""
        beste, gruppen = {}, {}
        alle = list(self.erw.values())
        for i, e in enumerate(alle):
            gruppen.setdefault(tuple(e.nachnamen()), []).append(i)
        paare = []                              # jede Namensgruppe nur einmal mit jeder anderen vergleichen
        for x, y in combinations_with_replacement(sorted(gruppen), 2):
            if any(self.namen.nachname(p, q, GLEICHER_NAME) >= GLEICHER_NAME for p in x for q in y):
                paare += (combinations(gruppen[x], 2) if x == y else
                          ((min(i, j), max(i, j)) for i in gruppen[x] for j in gruppen[y]))
        for i, j in sorted(paare):
            a, b = alle[i], alle[j]
            pa, pb = self.person_von.get(a.id, a.id), self.person_von.get(b.id, b.id)
            if pa == pb:
                continue
            v = self.vergleiche(a, b)
            if v and self.stufe(v[0]):
                k = frozenset((pa, pb))
                if k not in beste or v[0] > beste[k][0]:
                    beste[k] = (*v, a, b)
        # Ein Widerspruch zwischen irgendwelchen Erwähnungen beider Personen schließt das Paar aus.
        gut = []
        for k, (punkte, gruende, a, b) in beste.items():
            gruppen = [self._gruppe(x) for x in k]
            if any(self._widerspruch(x, y) for x in gruppen[0] for y in gruppen[1]):
                continue
            gut.append((punkte, gruende, a, b))
        return sorted(gut, key=lambda t: -t[0])

    def _gruppe(self, key):
        if key in self.personen:
            return [self.erw[z["id"]] for z in self.personen[key]["erwaehnungen"] if z["id"] in self.erw]
        return [self.erw[key]]

    def _widerspruch(self, a, b):
        if a.eintrag_id == b.eintrag_id or frozenset((a.id, b.id)) in self.ausschluss:
            return True
        ga, gb = a.geburt(), b.geburt()
        if max(ga[0], gb[0]) > min(ga[1], gb[1]):
            return True
        return any(x.tot_ab() is not None and (y.lebt_im() or 0) > x.tot_ab() for x, y in ((a, b), (b, a)))

    # -- Familiennamen über Schreibvarianten hinweg

    def namensgruppen(self):
        namen = sorted({e.nn for e in self.erw.values() if e.nn and "…" not in e.nn},
                       key=lambda n: (-self.f_nn[falten(self.namen.grundform(n, "nach"))], n))
        gruppen = []
        for n in namen:
            for g in gruppen:
                if self.namen.nachname(n, g[0], 0.9) >= 0.9:
                    g.append(n)
                    break
            else:
                gruppen.append([n])
        return gruppen

    # -- Prüfung

    def scans(self):
        """Alle Bilder der Kirchenbücher mit Film, Bildnummer und dem Zeitraum der Einträge darauf."""
        for s in self.seiten:
            if "Sekundär" in s["seite"]["quellenart"]:
                continue
            bilder = s["seite"].get("bilder") or []
            for i, b in enumerate(bilder, 1):
                m = re.search(r"Film (i\d+|noch unbekannt), Bild (\d+)", b["herkunft"])
                tage = [e["datum"] for e in s["eintraege"] if e["art"] != "amtspersonen"
                        and (i in (e.get("bild") or []) or len(bilder) == 1)]
                yield {"seite": s["seite"], "pfad": s["pfad"], "bild": b, "film": m[1] if m else None,
                       "nr": int(m[2]) if m else None, "tage": (min(tage), max(tage)) if tage else None}

    def pruefen(self):
        fehler, hinweise = [f"{i}: ID doppelt vergeben" for i in self.doppelt], []
        ids = Counter(s["seite"].get("id") for s in self.seiten)
        fehler += [f"Seiten-ID {i} kommt {n}-mal vor" for i, n in ids.items() if n > 1]
        for s in self.seiten:
            kopf, wo = s["seite"], s["pfad"].relative_to(self.basis)
            fehler += [f"{wo}: Feld „{f}“ fehlt" for f in PFLICHT_SEITE if not kopf.get(f)]
            for b in kopf.get("bilder") or []:
                if not (s["pfad"] / b["datei"]).exists():
                    fehler.append(f"{wo}: Bild {b['datei']} fehlt")
            if not kopf.get("signatur") and "Sekundär" not in kopf["quellenart"]:
                hinweise.append(f"{kopf['id']}: Archivsignatur fehlt")
            for e in s["eintraege"]:
                eid = f"{kopf['id']}-{e['nr']}"
                if e["art"] not in ARTEN:
                    fehler.append(f"{eid}: unbekannte Art „{e['art']}“")
                for f in ("datum", "ereignis"):
                    if e.get(f) is not None and not isinstance(e[f], date):
                        fehler.append(f"{eid}: {f} ist kein Datum (JJJJ-MM-TT)")
                if e.get("ereignis") and e["ereignis"] > e["datum"]:
                    fehler.append(f"{eid}: Ereignis liegt nach dem Eintrag")
                if e["art"] != "amtspersonen":
                    fehler += [f"{eid}: „{f}“ fehlt" for f in ("original", "uebersetzung") if not e.get(f)]
                nummern = {p["nr"] for p in e.get("personen") or []}
                for p in e.get("personen") or []:
                    if p["rolle"] not in ROLLEN:
                        fehler.append(f"{eid}.{p['nr']}: unbekannte Rolle „{p['rolle']}“")
                    if p.get("geburt") and not (len(p["geburt"]) == 2 and p["geburt"][0] <= p["geburt"][1]):
                        fehler.append(f"{eid}.{p['nr']}: geburt muss [frühestens, spätestens] sein")
                    if p.get("unterschrift") not in (None, "ja", "nein"):
                        fehler.append(f"{eid}.{p['nr']}: unterschrift muss ja oder nein sein")
                if e.get("eltern") not in (None, *PAARE_OHNE_TRAUUNG):
                    fehler.append(f"{eid}: eltern kennt nur „verlobt“ und „unverheiratet“")
                for b in e.get("beziehungen") or []:
                    if not {b["von"], b["zu"]} <= nummern:
                        fehler.append(f"{eid}: Beziehung verweist auf fehlende Person")
        gesehen = Counter()
        for key, p in self.personen.items():
            for z in p["erwaehnungen"]:
                gesehen[z["id"]] += 1
                if z["id"] not in self.erw:
                    fehler.append(f"personen.yaml/{key}: Erwähnung {z['id']} gibt es nicht")
                if z["sicherheit"] not in SICHERHEITEN:
                    fehler.append(f"personen.yaml/{key}: Sicherheit „{z['sicherheit']}“ unbekannt")
            gruppe = [z for z in p["erwaehnungen"] if z["id"] in self.erw]
            for x, y in combinations(gruppe, 2):
                if self._widerspruch(self.erw[x["id"]], self.erw[y["id"]]):
                    fehler.append(f"personen.yaml/{key}: {x['id']} und {y['id']} widersprechen sich (Zeit oder Ausschluss)")
        for f in self.familien:
            fehler += [f"familien.yaml/{f['name']}: Beleg {b} gibt es nicht" for b in f.get("belege", []) if b not in self.eintraege]
        scans = defaultdict(list)
        for x in self.scans():
            wo = f"{x['seite']['id']}, {x['bild']['datei']}"
            if x["film"]:
                scans[x["film"], x["nr"]].append(wo)
            elif "Ancestry" in x["bild"]["herkunft"]:
                fehler.append(f"{wo}: Film und Bildnummer sind aus „herkunft“ nicht zu lesen")
            m = re.fullmatch(r"(i\d+)-(\d+)\.jpg", x["bild"].get("original") or "")
            if m and (m[1], int(m[2])) != (x["film"], x["nr"]):
                fehler.append(f"{wo}: Originaldatei und „herkunft“ nennen verschiedene Bilder")
        fehler += [f"{film}, Bild {nr} ist doppelt erfasst: {'; '.join(w)}" for (film, nr), w in scans.items() if len(w) > 1]
        fehler += [f"personen.yaml: {i} ist mehreren Personen zugeordnet" for i, n in gesehen.items() if n > 1]
        fehler += [f"nicht_identisch: Erwähnung {i} gibt es nicht" for k in self.ausschluss for i in k if i not in self.erw]
        fehler += [f"vermutet: Erwähnung {v[k]} gibt es nicht" for v in self.vermutet for k in ("von", "zu") if v[k] not in self.erw]
        return fehler, hinweise


# ---------------------------------------------------------------- Ausgabe

def d(datum):
    return f"{datum.day}.{datum.month}.{datum.year}"


def zelle(text):
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def tabelle(kopf, zeilen):
    return "\n".join(["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
                     + ["| " + " | ".join(zelle(z) for z in zeile) + " |" for zeile in zeilen]) + "\n"


def schreibe(pfad, text):
    pfad.write_text(ERZEUGT + text.rstrip() + "\n", "utf-8")
    return pfad


def zitat(text):
    return "\n".join("> " + z if z else ">" for z in text.replace("<", "‹").replace(">", "›").rstrip().split("\n"))


def personentitel(db, eid):
    key = db.person_von.get(eid)
    return db.personen[key]["name"] if key else db.erw[eid].norm


def rel(ziel, von):
    return os.path.relpath(ziel, von).replace(" ", "%20")


def lesefassung(db, s):
    k, t = s["seite"], []
    t.append(f"# {k['titel']}\n")
    felder = [("Kennung", k["id"]), ("Ort", k["ort"]), ("Quellenart", k["quellenart"]),
              ("Jahr", str(k["jahr"]) + (" (erschlossen)" if k.get("jahr_sicher") is False else "")),
              ("Datierung", k.get("datierung")), ("Schreiber", k.get("schreiber")), ("Archiv", k.get("archiv")),
              ("Signatur", k.get("signatur") or "fehlt noch"), ("Link", k.get("link")), ("Stand", k["status"])]
    t.append(tabelle(["Feld", "Wert"], [f for f in felder if f[1]]))
    if k.get("bemerkungen"):
        t.append("**Zur Seite**\n\n" + "\n".join(f"- {b}" for b in k["bemerkungen"]) + "\n")
    for i, b in enumerate(k.get("bilder") or [], 1):
        t.append(f"![Seite {i}]({b['datei']})\n\n*Bild {i}: {b['datei']}, Herkunft: {b['herkunft']}"
                 + (f"; Originaldatei `{b['original']}`" if b.get("original") else "") + "*\n")
    t.append("*Zeichen: `[...]` unleserlich, `[wort?]` unsicher, `‹...›` aufgelöste Abkürzung, `{...}` gestrichen, "
             "`||` Seitenwechsel.*\n")
    for e in s["eintraege"]:
        eid = f"{k['id']}-{e['nr']}"
        t.append(f"\n## {eid} · {ARTEN[e['art']]} · {e.get('titel', '')}\n")
        if e["art"] != "amtspersonen":
            kopf = [f"**Eintrag:** {d(e['datum'])}" + (" (geschätzt)" if e.get("datum_unsicher") else "")]
            if e.get("ereignis"):
                wort = "Geburt" if e["art"] == "taufe" else "Tod"
                kopf.append(f"**{wort}:** {d(e['ereignis'])}")
            if e.get("rand"):
                kopf.append(f"**Randvermerk:** {e['rand']}")
            if e.get("bild"):
                kopf.append("**Bild:** " + ", ".join(map(str, e["bild"])))
            t.append(" · ".join(kopf) + "\n")
            zeilen = e["original"].replace("<", "‹").replace(">", "›").rstrip()
            if max(map(len, zeilen.split("\n"))) > 160:     # Fließtext aus Drucken: umbrechen lassen
                t.append("**Original**\n\n" + zitat(zeilen.replace("\n", "\n\n")) + "\n")
            else:
                t.append(f"**Original**\n\n```text\n{zeilen}\n```\n")
            t.append(f"**Übersetzung**\n\n{zitat(e['uebersetzung'].rstrip().replace(chr(10), chr(10) * 2))}\n")
        if e.get("anmerkungen"):
            t.append("**Anmerkungen**\n\n" + "\n".join(f"- {a}" for a in e["anmerkungen"]) + "\n")
        if e.get("personen"):
            zeilen = []
            for p in e["personen"]:
                pid = f"{eid}.{p['nr']}"
                angaben = [p.get("beruf"), p.get("stand"), p.get("ort"), p.get("beiname"), p.get("bemerkung")]
                if p.get("alter") is not None:
                    angaben.append(alter_text(p["alter"]))
                if p.get("unterschrift"):
                    angaben.append("unterschreibt" if p["unterschrift"] == "ja" else "kann nicht unterschreiben")
                if p.get("lesung") == "unsicher":
                    angaben.append("Lesung unsicher" + (f" (auch: {', '.join(p['varianten'])})" if p.get("varianten") else ""))
                key = db.person_von.get(pid)
                zeilen.append([pid, p["name"], ROLLEN[p["rolle"]], "; ".join(a for a in angaben if a),
                               db.personen[key]["name"] if key else ""])
            t.append(tabelle(["Erwähnung", "wie geschrieben", "Rolle", "Angaben", "Person"], zeilen))
    return schreibe(s["pfad"] / "lesefassung.md", "\n".join(t))


def alter_text(alter):
    if alter < 0.1:
        return f"{round(alter * 365)} Tage alt"
    return f"{round(alter * 12)} Monate alt" if alter < 2 else f"{alter} Jahre alt"


def index(db):
    zeilen = []
    for s in db.seiten:
        for e in s["eintraege"]:
            if e["art"] != "amtspersonen":
                zeilen.append([("um " + str(e["datum"].year)) if e.get("datum_unsicher") else e["datum"].isoformat(), s["seite"]["ort"], ARTEN[e["art"]],
                               e.get("titel", ""), f"[{s['seite']['id']}-{e['nr']}]({rel(s['pfad'], db.basis)}/lesefassung.md)"])
    zeilen.sort(key=lambda z: z[0].removeprefix("um "))
    seiten = [[f"[{s['seite']['id']}]({rel(s['pfad'], db.basis)}/lesefassung.md)", s["seite"]["titel"],
               s["seite"]["quellenart"], len(s["seite"].get("bilder") or []),
               sum(e["art"] != "amtspersonen" for e in s["eintraege"]), s["seite"]["status"]] for s in db.seiten]
    schreibe(db.basis / "INDEX.md", "# Alle erfassten Seiten und Einträge\n\n## Seiten\n\n"
             + tabelle(["Kennung", "Titel", "Quellenart", "Bilder", "Einträge", "Stand"], seiten)
             + "\n## Einträge nach Datum\n\n" + tabelle(["Datum", "Ort", "Art", "Betrifft", "Quelle"], zeilen))


def bereiche(nummern):
    """[1, 2, 3, 7] -> [(1, 3), (7, 7)]"""
    ergebnis = []
    for n in sorted(set(nummern)):
        if ergebnis and n == ergebnis[-1][1] + 1:
            ergebnis[-1] = (ergebnis[-1][0], n)
        else:
            ergebnis.append((n, n))
    return ergebnis


def bereich_text(von, bis):
    return f"{von:05d}" if von == bis else f"{von:05d} bis {bis:05d}"


def zeitraum(tage):
    if not tage:
        return ""
    return d(tage[0]) if tage[0] == tage[1] else f"{d(tage[0])} – {d(tage[1])}"


def scanliste(db):
    unbekannt = "noch unbekannt"
    alle = list(db.scans())
    filme = defaultdict(list)
    for x in alle:
        if x["film"]:
            filme[x["film"]].append(x)
    folge = sorted(filme, key=lambda f: (f == unbekannt, f))
    seite = lambda x: f"[{x['seite']['id']}]({rel(x['pfad'], db.basis)}/lesefassung.md)"
    ueberblick, detail, gesucht = [], [], []
    for film in folge:
        bilder = sorted(filme[film], key=lambda x: x["nr"])
        for sid in dict.fromkeys(x["seite"]["id"] for x in bilder):
            teil = [x for x in bilder if x["seite"]["id"] == sid]
            tage = [t for x in teil for t in x["tage"] or ()]
            ueberblick.append([film, ", ".join(bereich_text(*b) for b in bereiche(x["nr"] for x in teil)), len(teil),
                               teil[0]["seite"]["ort"], zeitraum((min(tage), max(tage))), seite(teil[0])])
        zeilen = []
        for x in bilder:
            nr = f"{x['nr']:05d}"
            if film != unbekannt:
                nr = f"[{nr}]({db.filme['adresse']}{film}-{nr})"
            zeilen.append([nr, x["seite"]["ort"], zeitraum(x["tage"]), seite(x), f"`{x['bild'].get('original', '')}`"])
        titel = f"Film {film}" if film != unbekannt else "Film noch unbekannt"
        detail.append(f"### {titel}\n\n" + tabelle(["Bild", "Ort", "Einträge vom", "Abschrift", "Hochgeladen als"], zeilen))
    for film, f in db.filme["filme"].items():
        da = {x["nr"] for x in filme.get(film, [])}
        for g in f.get("gesucht") or []:
            fehlt = bereiche(set(range(g["von"], g["bis"] + 1)) - da)
            if fehlt:
                gesucht.append([film, ", ".join(bereich_text(*b) for b in fehlt), g["was"]])
    notariat = [[n["signatur"], n["bilder"], n["anzahl"], n["was"], f"[Abschrift]({n['ordner']}/lesefassung.md)",
                 f"`{n['original']}`"] for n in db.filme.get("notariat") or []]
    ohne = [[x["seite"]["ort"], zeitraum(x["tage"]), seite(x), x["bild"]["herkunft"]] for x in alle if not x["film"]]
    schreibe(db.basis / "SCANS.md", f"""# Welche Scans sind schon da?

{len(alle)} Seiten aus Kirchenbüchern und dem Sterberegister sind erfasst, {len(alle) - len(ohne)} davon aus Ancestry-Filmen der Sammlung {db.filme['sammlung']}.

**So prüfst du ein Bild:** Ancestry nennt eine Datei beim Herunterladen zum Beispiel `i1686357-00419.jpg`. Vorn steht der Film, hinten das Bild. Beides steht auch in der Adresszeile. Der Betrachter selbst zählt um eins höher: „Bild 420 von 500“ ist `00419`.

## Überblick

{tabelle(["Film", "Vorhandene Bilder", "Anzahl", "Ort", "Einträge vom", "Abschrift"], ueberblick)}
## Noch gesucht

{tabelle(["Film", "Bilder", "Was dort steht oder stehen könnte"], gesucht)}
Weitere Wünsche, auch ohne bekannten Film, stehen in der [Suchliste](berichte/03_suchliste.md).

## Bild für Bild

Die Links führen zu Ancestry und gehen nur mit Zugang.

""" + "\n".join(detail) + f"""
## Ohne Filmnummer

Diese Seiten stammen aus dem Buch. Welcher Film es war, ist nicht vermerkt.

{tabelle(["Ort", "Einträge vom", "Abschrift", "Herkunft"], ohne)}
## Notariatsakten

Urkundenbände zählen oben nicht mit.

{tabelle(["Signatur", "Bilder", "Anzahl", "Was", "Abschrift", "Hochgeladen als"], notariat)}
Dokumente aus Stettin, Rotterdam und Berlin stehen nicht hier, sondern im [Quellenverzeichnis des Buchs](../docs/quellen.de.md).
""")


def register(db):
    pfad_von = {s["seite"]["id"]: rel(s["pfad"], db.basis / "personen") for s in db.seiten}
    t = ["# Personenregister\n", "Gleichgesetzte Personen stehen zuerst, danach alle übrigen Erwähnungen nach Familienname.\n",
         "## Zusammengeführte Personen\n"]
    kreise = defaultdict(list)
    for key, p in db.personen.items():
        kreise[p.get("kreis", "Sonstige")].append((key, p))
    for kreis, leute in kreise.items():
        t.append(f"### {kreis}\n")
        for key, p in leute:
            t.append(f"**{p['name']}** (`{key}`)" + (f" – {p['leben']}" if p.get("leben") else "") + "\n")
            zeilen = []
            for z in sorted(p["erwaehnungen"], key=lambda z: db.erw[z["id"]].datum):
                e = db.erw[z["id"]]
                zeilen.append([e.datum.isoformat(), f"[{e.id}]({pfad_von[e.seite['id']]}/lesefassung.md)", e.roh["name"],
                               ROLLEN[e.rolle], e.beruf or "", z["sicherheit"], z.get("grund", "")])
            t.append(tabelle(["Datum", "Erwähnung", "wie geschrieben", "Rolle", "Beruf", "Zuordnung", "Grund"], zeilen))
            if p.get("notiz"):
                t.append(f"*{p['notiz']}*\n")
    t.append("## Übrige Erwähnungen\n")
    rest = sorted((e for i, e in db.erw.items() if i not in db.person_von),
                  key=lambda e: (falten(e.nn or "zzz"), falten(e.vn or ""), e.datum))
    t.append(tabelle(["Name", "wie geschrieben", "Datum", "Rolle", "Beruf", "Ort", "Erwähnung"],
                     [[f"{e.nn or '?'}, {e.vn or '?'}", e.roh["name"], e.datum.isoformat(), ROLLEN[e.rolle], e.beruf or "",
                       e.ort or "", f"[{e.id}]({pfad_von[e.seite['id']]}/lesefassung.md)"] for e in rest]))
    schreibe(db.basis / "personen/register.md", "\n".join(t))


def kandidaten_bericht(db):
    t = ["# Mögliche Übereinstimmungen\n",
         "Das Programm schlägt nur vor. Gleichgesetzt wird erst, was von Hand in `personen.yaml` steht; "
         "Fehltreffer kommen dort unter `nicht_identisch`.\n",
         "Die Punkte sind Indizien, keine Wahrscheinlichkeiten: Seltene Namen, gleicher Beruf und gleiche Verwandte zählen viel, "
         "ein gemeinsames „Jean“ zählt wenig. Paare mit unvereinbaren Lebensdaten, Eltern oder Geschlechtern erscheinen nicht.\n"]
    alle = db.kandidaten()
    for stufe in ("stark", "prüfenswert", "vage"):
        treffer = [k for k in alle if db.stufe(k[0]) == stufe]
        t.append(f"## {stufe.capitalize()} ({len(treffer)})\n")
        if treffer:
            t.append(tabelle(["Punkte", "A", "B", "Gründe"],
                             [[f"{p:.1f}", kurz(a), kurz(b), "; ".join(g)] for p, g, a, b in treffer]))
        else:
            t.append("Keine.\n")
    schreibe(db.basis / "personen/kandidaten.md", "\n".join(t))


def berufsgruppe(nennungen):
    """Ordnet alle Nennungen eines Mannes einer der BERUFSGRUPPEN zu."""
    stand = {e.roh.get("stand") or "" for e in nennungen}
    beruf = " ".join(e.beruf or "" for e in nennungen)
    adel, herr, handel, handwerk, bauer, tagelohn, offen = BERUFSGRUPPEN
    if any(s.startswith(("noble", "Adel")) for s in stand):
        return adel
    if stand & {"Sieur", "Maître"}:
        return herr
    if re.search(HANDEL, beruf):
        return handel
    # Mancher „laboureur“ heißt ab 1741 „travailleur“, umgekehrt kommt es nicht vor. Er zählt weiter als Bauer.
    if "brassier" in beruf or "travailleur" in beruf and "laboureur" not in beruf:
        return tagelohn
    if "laboureur" in beruf or not beruf.strip() and any("Pächter" in e.roh.get("bemerkung", "") for e in nennungen):
        return bauer
    return handwerk if beruf.strip() else offen


def maenner_mit_beruf(db):
    """Alle Väter und Bräutigame aus BERUFE_AUS, jeder nur einmal: [(Gruppe, [Nennungen])].

    Fehlt dort der Beruf, zählen auch die übrigen Nennungen des Mannes aus denselben Jahren,
    etwa als Pate oder beim Begräbnis seiner Frau."""
    ort, von, bis = BERUFE_AUS
    leute, sonst = defaultdict(list), defaultdict(list)
    for e in db.erw.values():
        if e.seite["ort"] == ort and von <= e.jahr <= bis:
            (leute if e.rolle in ("vater", "braeutigam") else sonst)[db.person_von.get(e.id, e.id)].append(e)
    for person, es in leute.items():
        if not any(e.beruf for e in es):
            es += [e for e in sonst[person] if e.beruf]
    return [(berufsgruppe(es), es) for es in leute.values()]


def hauptberuf(gruppe, nennungen):
    """Ein Beruf je Mann, auf Deutsch. Meister und Gesellen zählen bei ihrem Beruf mit."""
    beruf = " ".join(e.beruf or "" for e in nennungen)
    _, herr, _, _, bauer, tagelohn, _ = BERUFSGRUPPEN
    if gruppe == herr and re.search(HANDEL, beruf):
        return "Kaufmann"
    if gruppe == bauer:
        return "Bauer mit eigenem Gespann" if "laboureur" in beruf else "Pächter"
    if gruppe == tagelohn:
        return "Tagelöhner" if "brassier" in beruf else "Arbeiter"
    deutsch = {re.sub(r"^Meister-|(?<!Schul)meister$|geselle$", "", b.split("(", 1)[-1].rstrip("?)"))
               for b in (e.beruf for e in nennungen) if b}
    return min(deutsch, key=lambda b: (len(b), b)) if deutsch else "ohne Angabe"


def berufszahlen(db):
    """Die Tabelle des Buchs: {Gruppe oder Zweig des Handwerks: Counter der Berufe}."""
    zahlen = defaultdict(Counter)
    for gruppe, es in maenner_mit_beruf(db):
        beruf = hauptberuf(gruppe, es)
        if gruppe == BERUFSGRUPPEN[3]:
            alle = " ".join(e.beruf or "" for e in es)
            gruppe = next(z for z, muster in GEWERBE.items() if re.search(muster, alle))
        zahlen[gruppe][beruf] += 1
    return zahlen


def berufsbericht(db):
    ort, *_ = BERUFE_AUS
    pfad_von = {s["seite"]["id"]: rel(s["pfad"], db.basis / "personen") for s in db.seiten}
    alle = maenner_mit_beruf(db)
    zahlen = berufszahlen(db)
    tage = [e.datum for _, es in alle for e in es]
    anteil = lambda n: "unter 1 %" if 0 < n / len(alle) < .01 else f"{100 * n / len(alle):.0f} %"
    zeile = lambda name, z: [name, z.total(), anteil(z.total()), ", ".join(f"{n} {b}" for b, n in z.most_common())]
    zeilen = []
    for g in BERUFSGRUPPEN:
        if g == BERUFSGRUPPEN[3]:
            n = sum(zahlen[z].total() for z in GEWERBE)
            zeilen += [[f"**{g}**", n, anteil(n), ""]] + [zeile(f"– {z}", zahlen[z]) for z in GEWERBE]
        else:
            zeilen.append(zeile(f"**{g}**", zahlen[g]))
    zeilen.append(["**zusammen**", len(alle), "100 %", ""])
    t = [f"# Berufe in {ort}\n",
         f"Gezählt sind alle Väter und Bräutigame aus Taufen, Hochzeiten und Begräbnissen vom {d(min(tage))} bis zum {d(max(tage))}. "
         "Wer mehrfach vorkommt, zählt einmal, soweit er in `personen.yaml` zusammengeführt ist. "
         "Einige Bräutigame und Bauern wohnten in den Weilern oder in Nachbarorten. "
         "Fehlt der Beruf, zählt die Angabe aus einem anderen Eintrag derselben Jahre, etwa vom Begräbnis der Ehefrau.\n",
         "Jeder Mann steht mit einem Beruf in der Tabelle. Wer Handel trieb und daneben ein Handwerk oder Gasthaus hatte, zählt bei den Händlern. "
         "Wer zuerst „laboureur“ (Bauer mit eigenem Gespann) und später „travailleur“ (Arbeiter) heißt, zählt als Bauer; "
         "wer „brassier“ und „travailleur“ heißt, als Tagelöhner.\n",
         f"## Alle Berufe ({len(alle)} Männer)\n",
         tabelle(["Gruppe", "Männer", "Anteil", "Berufe"], zeilen),
         "## Wer gezählt wurde\n"]
    for g in BERUFSGRUPPEN:
        t.append(f"### {g}\n")
        t.append(tabelle(["Name", "Beruf", "Ort", "Erwähnungen"], sorted(
            [personentitel(db, es[0].id), ", ".join(sorted({e.beruf for e in es if e.beruf})), es[0].ort or "",
             ", ".join(f"[{e.eintrag_id}]({pfad_von[e.seite['id']]}/lesefassung.md)" for e in sorted(es, key=lambda e: e.datum))]
            for h, es in alle if h == g)))
    schreibe(db.basis / "personen/berufe.md", "\n".join(t))


def kurz(e):
    return f"{e.roh['name']}, {ROLLEN[e.rolle]} {e.jahr} ({e.id})"


def familiennamen(db):
    t = ["# Familiennamen, die mehrfach vorkommen\n",
         "Gleicher Name heißt nicht gleiche Familie. Die Liste zeigt, wo sich das Weitersuchen lohnt. "
         "Schreibvarianten sind zusammengefasst.\n"]
    zeilen = []
    for g in db.namensgruppen():
        leute = {}
        for e in db.erw.values():
            if e.nn in g or set(e.roh.get("nn_alt", [])) & set(g):
                leute.setdefault(db.person_von.get(e.id, e.id), []).append(e)
        eintraege = {e.eintrag_id for es in leute.values() for e in es}
        if len(eintraege) < 2:
            continue
        jahre = sorted({e.jahr for es in leute.values() for e in es})
        zeilen.append((len(eintraege), [" / ".join(g), len(leute), len(eintraege), ", ".join(map(str, jahre)),
                       "; ".join(sorted({personentitel(db, es[0].id) for es in leute.values()}))]))
    zeilen.sort(key=lambda z: (-z[0], z[1][0]))
    t.append(tabelle(["Name", "Personen", "Einträge", "Jahre", "Wer"], [z[1] for z in zeilen]))
    if db.familien:
        t.append("## Was über die Familien bekannt ist\n")
        t.append(tabelle(["Familie", "Konfession", "Bekannt", "Vorbehalt", "Belege"],
                         [[f["name"], f.get("konfession"), f["bekannt"], f.get("vorbehalt", ""), ", ".join(f.get("belege", []))]
                          for f in db.familien]))
    schreibe(db.basis / "personen/familiennamen.md", "\n".join(t))


UNSICHER = " (Person unsicher)"


def netzwerk(db):
    """Zwei Diagramme: Umkreis der Cabos (Personen) und Verflechtung der Familien."""
    key = lambda i: db.person_von.get(i, i)
    unsicher = {z["id"] for p in db.personen.values() for z in p["erwaehnungen"] if z["sicherheit"] == "möglich"}
    kanten = {}
    for von, art, zu, klasse in sorted(db.bez, key=lambda k: bool(unsicher & {k[0], k[2]})):   # sichere zuerst
        a, b = key(von), key(zu)
        if a == b:
            continue
        if unsicher & {von, zu} and (a, b, art) not in kanten:
            art += UNSICHER
        kanten.setdefault((a, b, art), (klasse, []))[1].append(db.erw[von].eintrag_id)
    ist_cabos = {key(e.id) for e in db.erw.values() if e.nn == "Cabos"}
    kern = ist_cabos | {key(e.id) for e in db.erw.values() if "Cabos" in e.roh.get("nn_alt", [])}   # Ehefrauen
    nah = {k: v for k, v in kanten.items() if kern & {k[0], k[1]}}
    dabei = {x for k in nah for x in k[:2]}
    # Beziehungen der Nachbarn untereinander, soweit sie Familie sind
    nah.update({k: v for k, v in kanten.items() if k[0] in dabei and k[1] in dabei and v[0] in ("familie", "ehe", "hinweis")})
    nr = {k: f"n{i}" for i, k in enumerate(sorted(dabei))}
    name = lambda k: (db.personen[k]["name"] if k in db.personen else db.erw[k].norm).replace('"', "'")
    doppelt = {n for n, z in Counter(map(name, dabei)).items() if z > 1}
    einfach = name
    name = lambda k: einfach(k) + (f" [{db._gruppe(k)[0].ort}]" if einfach(k) in doppelt and db._gruppe(k)[0].ort else "")
    linien = ["graph LR"]
    for k in sorted(dabei):
        beruf = next((e.beruf for e in (db._gruppe(k)) if e.beruf), "")
        zusatz = f"<br/><i>{re.search(r'[(](.*)[)]', beruf).group(1)}</i>" if "(" in beruf and "," not in name(k) else ""
        linien.append(f'  {nr[k]}["{name(k)}{zusatz}"]' + (":::cabos" if k in ist_cabos else ""))
    for (a, b, art), (klasse, _) in sorted(nah.items()):
        pfeil = {"ehe": "===", "familie": "-->", "patenschaft": "-.->"}.get(klasse, "-.-")
        linien.append(f'  {nr[a]} {pfeil}|"{art}"| {nr[b]}')
    linien.append("  classDef cabos fill:#7a1f1f,color:#fff,stroke:#4a0f0f")

    gruppe = {n: " / ".join(g) for g in db.namensgruppen() for n in g}
    worte = {"ehe": "Ehe", "familie": "Verwandtschaft", "patenschaft": "Patenschaft", "zeugnis": "Zeuge oder Amt", "beruf": "Arbeit"}
    fam = defaultdict(lambda: defaultdict(set))
    for von, art, zu, klasse in db.bez:
        x, y = db.erw[von], db.erw[zu]
        if x.nn in gruppe and y.nn in gruppe and gruppe[x.nn] != gruppe[y.nn]:
            fam[tuple(sorted((gruppe[x.nn], gruppe[y.nn])))][klasse].add(x.eintrag_id)
    zeilen = sorted(([a, b, ", ".join(worte[x] for x in worte if x in k), ", ".join(sorted(set().union(*k.values())))] for (a, b), k in fam.items()),
                    key=lambda z: (0 if "Cabos" in z[:2] else 1, z[0], z[1]))
    t = ["# Netzwerk\n", "## Umkreis der Familie Cabos\n",
         "Dicke Linie: Ehe. Pfeil: Verwandtschaft. Gestrichelt: Patenschaft, Zeugnis oder Beruf. "
         "„X → Vater → Y“ heißt: X ist Vater von Y. "
         "„(Person unsicher)“ heißt: Die Beziehung steht in der Quelle, aber wer dort gemeint ist, ist nur möglich. "
         "Gleiche Namen in zwei Kästen sind Absicht: Entweder nennt die Quelle zwei Personen, oder die Gleichsetzung ist nicht belegt.\n",
         "```mermaid\n" + "\n".join(linien) + "\n```\n",
         "## Belege\n",
         tabelle(["Von", "Beziehung", "Zu", "Belege"],
                 [[name(a), art, name(b), ", ".join(sorted(set(ids)))] for (a, b, art), (_, ids) in
                  sorted(nah.items(), key=lambda x: (name(x[0][0]), name(x[0][1])))]),
         "## Verbindungen zwischen Familiennamen\n",
         tabelle(["Name", "Name", "Art", "Belege"], zeilen)]
    schreibe(db.basis / "personen/netzwerk.md", "\n".join(t))
    return kanten, name


def exporte(db, kanten, name):
    def csv_datei(datei, kopf, zeilen):
        with open(db.basis / "personen/export" / datei, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(kopf)
            w.writerows(zeilen)

    (db.basis / "personen/export").mkdir(exist_ok=True)
    csv_datei("erwaehnungen.csv", ["id", "datum", "art", "ort_register", "wie_geschrieben", "vorname", "nachname", "rolle", "geschlecht",
                                   "alter", "beruf", "stand", "ort", "unterschrift", "lebt", "lesung", "varianten", "geburt_von",
                                   "geburt_bis", "person"],
              [[e.id, e.datum, e.eintrag["art"], e.seite["ort"], e.roh["name"], e.vn, e.nn, e.rolle, e.g, e.roh.get("alter"), e.beruf,
                e.roh.get("stand"), e.ort, e.roh.get("unterschrift"), e.roh.get("lebt"), e.roh.get("lesung", "sicher"),
                " ".join(e.roh.get("varianten", [])), *e.geburt(), db.person_von.get(e.id)] for e in db.erw.values()])
    csv_datei("beziehungen.csv", ["von", "von_name", "beziehung", "zu", "zu_name", "klasse", "belege"],
              [[a, name(a), art, b, name(b), kl, " ".join(sorted(set(ids)))] for (a, b, art), (kl, ids) in sorted(kanten.items())])


def suche(db, text, jahr=None, ort=None, anzahl=12):
    """Findet Erwähnungen trotz abweichender Schreibung."""
    teile = text.split()
    treffer = []
    for e in db.erw.values():
        if not e.nn:
            continue
        nn = lambda q: max(db.namen.nachname(q, n) for n in e.nachnamen())
        if len(teile) == 1:
            s_vn = db.namen.vorname(text, e.vn) if e.vn else 0
            wert = max(nn(text), 0.8 * s_vn if s_vn >= 0.85 else 0)
        else:
            wert = 0.0
            for i in range(1, len(teile)):
                v, n = " ".join(teile[:i]), " ".join(teile[i:])
                s_vn = db.namen.vorname(v, e.vn) if e.vn else 0.5
                wert = max(wert, 0.65 * nn(n) + 0.35 * s_vn)
            wert = max(wert, 0.9 * nn(text))
        zusatz = []
        if jahr:
            von, bis = e.geburt()
            tot = e.tot_ab()
            if von > jahr or (tot and tot < jahr) or jahr - bis > 95:
                wert -= 0.25
                zusatz.append(f"{jahr} zeitlich unpassend")
        if ort and falten(ort) not in e.ortskern():
            wert -= 0.05
        if wert >= 0.6:
            treffer.append((wert, e, zusatz))
    treffer.sort(key=lambda t: (-t[0], t[1].datum))
    return treffer[:anzahl]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="befehl", required=True)
    sub.add_parser("pruefen", help="Daten auf Fehler und Widersprüche prüfen")
    sub.add_parser("bauen", help="prüfen und alle Lesefassungen, Register und Tabellen neu erzeugen")
    s = sub.add_parser("suche", help="unscharfe Namenssuche")
    s.add_argument("name")
    s.add_argument("--jahr", type=int)
    s.add_argument("--ort")
    a = ap.parse_args(argv)
    db = Datenbank()

    if a.befehl == "suche":
        treffer = suche(db, a.name, a.jahr, a.ort)
        for wert, e, zusatz in treffer:
            print(f"{wert:4.0%}  {e.id:<11} {e.datum}  {e.roh['name']} – {ROLLEN[e.rolle]}"
                  + (f", {e.beruf}" if e.beruf else "") + (f"  -> {db.person_von[e.id]}" if e.id in db.person_von else "")
                  + (f"  [{'; '.join(zusatz)}]" if zusatz else ""))
        if not treffer:
            print("Nichts Ähnliches gefunden.")
        return 0

    fehler, hinweise = db.pruefen()
    for f in fehler:
        print("FEHLER  ", f)
    for h in hinweise:
        print("Hinweis ", h)
    print(f"{len(db.seiten)} Seiten, {sum(e['art'] != 'amtspersonen' for _, e in db.eintraege.values())} Einträge, "
          f"{len(db.erw)} Erwähnungen, {len(db.personen)} zusammengeführte Personen, {len(fehler)} Fehler")
    if fehler:
        return 1
    if a.befehl == "bauen":
        for seite in db.seiten:
            lesefassung(db, seite)
        index(db)
        scanliste(db)
        register(db)
        kandidaten_bericht(db)
        familiennamen(db)
        berufsbericht(db)
        exporte(db, *netzwerk(db))
        print("Lesefassungen, INDEX.md, SCANS.md, Register, Kandidaten, Familiennamen, Berufe, Netzwerk und CSV neu erzeugt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
