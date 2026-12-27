"""python3 -m unittest discover -s forschung/werkzeuge"""
import unittest
from itertools import combinations

from personendb import Datenbank, aehnlichkeit, suche


class Namensvergleich(unittest.TestCase):
    def test_schreibvarianten_liegen_nah(self):
        for a, b in [("Massip", "Massis"), ("Linon", "Simon"), ("Seyt", "Feyt"), ("Cabos", "Cabot"),
                     ("Souille", "Souillé"), ("Thuet", "Tuet"), ("Delpech", "Delpeche"), ("de Lanause", "Lanauze"),
                     ("Teulieres", "Teulière"), ("Grifolet", "Grifoulet"), ("St Geniés", "Sainct Genies")]:
            self.assertGreaterEqual(aehnlichkeit(a, b), 0.8, (a, b))

    def test_verschiedene_namen_liegen_weit(self):
        for a, b in [("Cabos", "Rey"), ("Lacombe", "Lacoste"), ("Lacroix", "Lacombe"), ("Cabos", "Calvet"),
                     ("Fournier", "Fontalbe"), ("Delteil", "Delbrel"), ("Massip", "Miquel")]:
            self.assertLess(aehnlichkeit(a, b), 0.72, (a, b))


class Bestand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = Datenbank()

    def test_daten_fehlerfrei(self):
        self.assertEqual(self.db.pruefen()[0], [])

    def test_gesicherte_personen_werden_wiedergefunden(self):
        """Das Programm muss die von Hand gesicherten Gleichsetzungen auch selbst vorschlagen."""
        verfehlt = []
        for key, p in self.db.personen.items():
            ids = [z["id"] for z in p["erwaehnungen"] if z["sicherheit"] == "sicher"]
            for a, b in combinations(ids, 2):
                v = self.db.vergleiche(self.db.erw[a], self.db.erw[b])
                if not v or not self.db.stufe(v[0]):
                    verfehlt.append((key, a, b, v))
        self.assertEqual(verfehlt, [])

    def test_familien_mit_falschem_beleg_fallen_auf(self):
        db = Datenbank()
        db.familien = [{"name": "Probe", "bekannt": "-", "belege": ["X9999-1"]}]
        self.assertTrue(any("X9999-1" in f for f in db.pruefen()[0]))

    def test_ausgeschlossene_paare_bleiben_getrennt(self):
        for paar in self.db.ausschluss:
            a, b = (self.db.erw[i] for i in paar)
            self.assertIsNone(self.db.vergleiche(a, b))

    def test_gleichnamige_paten_sind_zwei_personen(self):
        von_id, zu_id = "C1747-7.5", "C1747-7.4"
        self.assertNotEqual(self.db.person_von[von_id], self.db.person_von[zu_id])
        self.assertIn((von_id, "vertritt bei der Taufe", zu_id, "hinweis"), self.db.bez)

    def test_suche_findet_falsch_gelesene_namen(self):
        for frage, erwartet in [("Etienne Prunet", "C1737-6.4"), ("Jeanne Michel", "C1737-5.1"), ("Geraud Simon", "C1737-4.2")]:
            self.assertEqual(suche(self.db, frage)[0][1].id, erwartet, frage)


if __name__ == "__main__":
    unittest.main()
