"""Tests für ehevertraege.py: python3 -m unittest test_ehevertraege (im Ordner werkzeuge)"""
import tempfile
import unittest
from pathlib import Path
from shutil import copy

import ehevertraege as ev


class Ehevertraege(unittest.TestCase):
    def test_ehevertraege_tabelle_stimmt(self):
        zeilen = ev.lade()
        self.assertEqual(ev.pruefe(zeilen), [])
        self.assertEqual((len(zeilen), sum(map(ev.zaehlt, zeilen))), (557, 553))
        with tempfile.TemporaryDirectory() as d:      # tabelle.md muss zur CSV passen
            for n in ("tabelle.csv", "einleitung.md"):
                copy(ev.ORDNER / n, d)
            ev.schreibe(Path(d))
            self.assertEqual((Path(d) / "tabelle.md").read_text("utf-8"), (ev.ORDNER / "tabelle.md").read_text("utf-8"))

    def test_ehevertraege_betraege_und_stand(self):
        self.assertEqual([ev.livres(t) for t in ("999:19", "16000", "rien", "")], [999.95, 16000, None, None])
        falsch = dict.fromkeys(ev.FELDER, "") | {"bild": "1", "zeile": "1", "er": "100", "sie": "50", "summe": "160"}
        self.assertEqual(len(ev.pruefe([falsch])), 1)
        stand = lambda beruf, vorname="Jean": ev.gruppe({"beruf": beruf, "vorname": vorname})
        self.assertEqual([stand("tailleur"), stand("tailleur", "Sr Jean"), stand("valet du curé"), stand("métayer"), stand(""),
                          stand("", "noble Louis"), stand("praticien")],
                         [ev.GRUPPEN[i] for i in (2, 0, 3, 1, 4, 0, 0)])
        self.assertEqual([ev.tag(t) for t in ("1751-01-24", "1771-05", "1775", "")], ["24.1.1751", "Mai 1771", "1775", ""])


if __name__ == "__main__":
    unittest.main()
