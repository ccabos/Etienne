#!/usr/bin/env python3
"""Liste der Eheverträge im Bezirk Caussade (AD 82, 2 C 545): prüft tabelle.csv und schreibt tabelle.md.

    python3 forschung/werkzeuge/ehevertraege.py

Von Hand gepflegt werden tabelle.csv und einleitung.md. Beträge in Livres, „999:19“ heißt 999 Livres 19 Sous,
„rien“ steht so in der Quelle, „nd“ heißt dort „non désigné“, „ne“ „non évalué“, leer heißt: Spalte leer oder nur ein Strich.
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from statistics import median

ORDNER = Path(__file__).resolve().parents[1] / "notariatsakten/caussade_ehevertraege_1750-1782"
FELDER = ["bild", "zeile", "name", "vorname", "beruf", "ort", "frau", "er", "sie", "summe", "datum", "notar", "bemerkung"]
GRUPPEN = ("Herren und Kaufleute", "Bauern und Pächter", "Handwerker, Müller, Wirte, kleine Händler",
           "Tagelöhner, Arbeiter, Knechte", "Übrige")
ARBEIT = r"\[?brassier|travailleur|journalier|valet|domestique"
MONATE = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def lade(ordner=ORDNER):
    with open(ordner / "tabelle.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def livres(text):
    """„999:19“ -> 999.95; alles andere als eine Zahl -> None"""
    m = re.fullmatch(r"(\d+)(?::(\d+))?", text)
    return int(m[1]) + int(m[2] or 0) / 20 if m else None


def gruppe(z):
    """Stand des Mannes. Wer „Sieur“, „Maître“ oder „noble“ heißt, zählt zur ersten Gruppe, auch als Handwerker."""
    if re.match(r"(Sr|Me|noble) ", z["vorname"]) or re.match(r"bourgeois|marchand|praticien|avocat|procureur|négociant", z["beruf"]):
        return GRUPPEN[0]
    if re.match(r"laboureur|métayer|bordier", z["beruf"]):
        return GRUPPEN[1]
    if re.match(ARBEIT, z["beruf"]):
        return GRUPPEN[3]
    return GRUPPEN[4] if re.match(r"dragon|\[\.\.\.\]|$", z["beruf"]) else GRUPPEN[2]


def zaehlt(z):
    """Die gestrichene und die leere Zeile sind keine Verträge, doppelt eingetragene zählen einmal."""
    return any(z[f] for f in ("frau", "er", "sie", "summe", "notar")) and not z["bemerkung"].startswith("Wiederholung von")


def pruefe(zeilen):
    fehler, je_bild = [], defaultdict(list)
    for z in zeilen:
        wo = f"Bild {z['bild']}, Zeile {z['zeile']}"
        je_bild[int(z["bild"])].append(int(z["zeile"]))
        for f in ("er", "sie", "summe"):
            if z[f] and z[f] not in ("rien", "nd", "ne") and livres(z[f]) is None:
                fehler.append(f"{wo}: Betrag „{z[f]}“ ist nicht zu lesen")
        er, sie, summe = (livres(z[f]) for f in ("er", "sie", "summe"))
        if None not in (er, sie, summe) and er + sie != summe:
            fehler.append(f"{wo}: {z['er']} + {z['sie']} ergibt nicht {z['summe']}")
        if len(z["datum"]) == 10:
            date.fromisoformat(z["datum"])
    fehler += [f"Bild {b}: Zeilennummern haben Lücken" for b, n in je_bild.items() if n != list(range(1, len(n) + 1))]
    return fehler


def tag(iso):
    teile = [int(t) for t in iso.split("-")] if iso else []
    if len(teile) == 3:
        return f"{teile[2]}.{teile[1]}.{teile[0]}"
    if len(teile) == 2:
        return f"{MONATE[teile[1] - 1]} {teile[0]}"
    return str(teile[0]) if teile else ""


def betrag(text):
    return text.replace(":", " l ") + " s" if ":" in text else text


def zahl(n):
    return f"{n:,.0f}".replace(",", ".")


def tabelle(kopf, zeilen):
    sauber = lambda t: str(t).replace("|", "\\|").replace("<", "‹").replace(">", "›")
    return "\n".join(["| " + " | ".join(kopf) + " |", "|" + "---|" * len(kopf)]
                     + ["| " + " | ".join(map(sauber, z)) + " |" for z in zeilen]) + "\n"


def auswertung(vertraege):
    zeilen = []
    for g in GRUPPEN:
        alle = [z for z in vertraege if gruppe(z) == g]
        sie = sorted(w for z in alle if (w := livres(z["sie"])) is not None)
        if g != GRUPPEN[4]:
            zeilen.append([g, len(alle), len(sie), zahl(median(sie)), f"{zahl(sie[0])} bis {zahl(sie[-1])}"])
    return zeilen


def schreibe(ordner=ORDNER):
    zeilen = lade(ordner)
    fehler = pruefe(zeilen)
    vertraege = [z for z in zeilen if zaehlt(z)]
    groesste = sorted((z for z in vertraege if livres(z["sie"])), key=lambda z: -livres(z["sie"]))[:10]
    notare = Counter(re.sub(r" (à|fils|père|de|Lavaurette|Caussade|Cayriech|et) ?.*", "", z["notar"]).lower()
                     .replace("gaillard", "gailhard").replace("galhiard", "gailhard").replace("vaysse", "vaisse")
                     .replace("aboulene", "aboulenc") for z in vertraege if z["notar"] and z["notar"] != "[...]")
    teile = [(ordner / "einleitung.md").read_text("utf-8").rstrip(),
             "\n\n## Wie viel brachte eine Braut mit?\n",
             tabelle(["Stand des Mannes", "Verträge", "davon mit Betrag für die Frau", "Mitte (Median) in Livres",
                      "Spanne"], auswertung(vertraege)),
             "\nMedian heißt: Die eine Hälfte lag darunter, die andere darüber. Verträge, in denen bei der Frau „rien“ "
             "oder kein Betrag steht, sind nicht mitgerechnet.\n",
             "\n**Die zehn höchsten Beträge für die Frau**\n",
             tabelle(["Livres", "Mann", "Frau", "Jahr", "Zeile"],
                     [[zahl(livres(z["sie"])), ", ".join(t for t in (f"{z['vorname']} {z['name']}", z["beruf"], z["ort"]) if t),
                       z["frau"], z["datum"][:4], f"{z['bild']}-{z['zeile']}"] for z in groesste]),
             "\n**Verträge je Notar:** " + ", ".join(f"{n.capitalize() if n != 's. s. p.' else 'ohne Notar'} {a}"
                                                     for n, a in notare.most_common()) + ".\n",
             "\n## Alle Zeilen\n"]
    for bild in dict.fromkeys(z["bild"] for z in zeilen):
        teil = [z for z in zeilen if z["bild"] == bild]
        teile.append(f"\n### Bild {bild}\n\n[Bild öffnen](bild-{int(bild):02d}.jpg), Originaldatei `ad82_2_c_545_{bild}.jpg`\n")
        teile.append(tabelle(["Nr.", "Mann", "Beruf", "Ort", "Frau", "er", "sie", "Datum", "Notar", "Bemerkung"],
                             [[f"{bild}-{z['zeile']}", f"{z['name']} {z['vorname']}".strip(), z["beruf"], z["ort"], z["frau"],
                               betrag(z["er"]), betrag(z["sie"]), tag(z["datum"]), z["notar"],
                               "; ".join(t for t in (f"zusammen {betrag(z['summe'])}" if z["summe"] else "", z["bemerkung"].strip()) if t)]
                              for z in teil]))
    (ordner / "tabelle.md").write_text("<!-- Erzeugt von werkzeuge/ehevertraege.py, nicht von Hand ändern -->\n\n"
                                       + "\n".join(t.rstrip("\n") + "\n" for t in teile), "utf-8")
    return zeilen, vertraege, fehler


if __name__ == "__main__":
    alle, echte, probleme = schreibe()
    print(f"{len(alle)} Zeilen, {len(echte)} Verträge, {len(probleme)} Fehler")
    print("\n".join(probleme))
    sys.exit(bool(probleme))
