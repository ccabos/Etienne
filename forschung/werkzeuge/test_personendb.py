"""python3 -m unittest discover -s forschung/werkzeuge"""
import unittest
from itertools import combinations

from personendb import BERUFSGRUPPEN, Datenbank, aehnlichkeit, bereiche, berufszahlen, maenner_mit_beruf, suche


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

    def test_abkuerzung_aendert_kein_ergebnis(self):
        """Mit Schwelle bricht der Vergleich früher ab, ähnliche Namen behalten ihren Wert."""
        namen = ["Cabos", "Cabot", "Massip", "Massis", "Lacam", "Lacan", "Lacau", "Vayssié", "Vaysset",
                 "Picontal", "Pechcontal", "Teulières", "Tuilleres", "Thuet", "Imbert", "Unbert"]
        for a, b in combinations(namen, 2):
            voll, kurz = aehnlichkeit(a, b), aehnlichkeit(a, b, 0.78)
            self.assertEqual(kurz >= 0.78, voll >= 0.78, (a, b))
            if voll >= 0.78:
                self.assertEqual(kurz, voll, (a, b))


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

    def test_doppelt_erfasster_scan_faellt_auf(self):
        db = Datenbank()
        a, b = [x for x in db.scans() if x["film"] == "i1686357"][:2]
        b["bild"]["herkunft"] = a["bild"]["herkunft"]
        self.assertTrue(any("doppelt erfasst" in f for f in db.pruefen()[0]))

    def test_bildnummern_werden_zu_bereichen(self):
        self.assertEqual(bereiche([7, 1, 3, 2, 3]), [(1, 3), (7, 7)])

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
            treffer = suche(self.db, frage)
            beste = [t[1].id for t in treffer if t[0] == treffer[0][0]]      # Namensgleiche teilen sich den ersten Platz
            self.assertIn(erwartet, beste, frage)

    def test_vermutete_verwandtschaft_steht_im_netz_und_wird_geprueft(self):
        self.assertIn(("C1737a-21.3", "wohl Schwester", "C1737-6.2", "familie"), self.db.bez)
        db = Datenbank()
        db.vermutet = [{"von": "X9999-1.1", "art": "wohl Bruder", "zu": "C1737-6.2"}]
        self.assertTrue(any("X9999-1.1" in f for f in db.pruefen()[0]))

    def test_nur_moegliche_zuordnung_ist_im_netz_als_unsicher_markiert(self):
        """„Sr Cabos“ von 1734 hat keinen Vornamen; dass es Laurens war, ist nur möglich."""
        netz = (self.db.basis / "personen/netzwerk.md").read_text(encoding="utf-8")
        self.assertIn("| Jean Olieu, Halbpächter des Sieur Cabos | Halbpächter (Person unsicher) | Laurens Cabos | MS1732-21 |", netz)

    def test_marianne_und_marie_anne_sind_derselbe_vorname(self):
        self.assertEqual(self.db.namen.vorname("Marianne", "Marie-Anne"), 1.0)
        self.assertEqual(self.db.namen.vorname("Marie-Anne", "Marie Anne"), 1.0)

    def test_doppelname_mit_bindestrich_passt_zum_einzelnen_vornamen(self):
        self.assertEqual(self.db.namen.vorname("Jean-Jacques", "Jean"), self.db.namen.vorname("Jean Jacques", "Jean"))
        self.assertGreaterEqual(self.db.namen.vorname("Jean-Jacques", "Jean"), 0.8)

    def test_verlobte_eltern_gelten_nicht_als_verheiratet(self):
        self.assertIn(("C1737a-71.2", "verlobt", "C1737a-71.3", "ehe"), self.db.bez)
        self.assertNotIn(("C1737a-71.2", "verheiratet", "C1737a-71.3", "ehe"), self.db.bez)

    def test_berufsstatistik_zaehlt_jeden_mann_einmal(self):
        gruppe_von = {e.id: g for g, es in maenner_mit_beruf(self.db) for e in es}
        self.assertEqual(sum(len(es) for _, es in maenner_mit_beruf(self.db)), len(gruppe_von))
        for eid, nr in (("C1737-6.2", 1), ("C1738-47.2", 1), ("C1737a-31.2", 0), ("C1737b-18.2", 2), ("C1737a-34.2", 4), ("C1737-24.2", 1)):
            self.assertEqual(gruppe_von[eid], BERUFSGRUPPEN[nr], eid)      # Laurens Cabos und der Notar: „Sieur“, „Maître“

    def test_berufsstatistik_nutzt_auch_andere_eintraege_desselben_mannes(self):
        gruppe_von = {e.id: g for g, es in maenner_mit_beruf(self.db) for e in es}
        self.assertEqual(gruppe_von["C1739-7.1"], BERUFSGRUPPEN[5])        # Tagelöhner erst beim Begräbnis der Frau
        self.assertEqual(gruppe_von["C1738b-29.2"], BERUFSGRUPPEN[0])      # Stand „Adel“, kein Beruf
        self.assertEqual(gruppe_von["C1738-88.1"], BERUFSGRUPPEN[2])       # Gastwirt und „négociant“
        zahlen = berufszahlen(self.db)
        self.assertEqual(sum(z.total() for z in zahlen.values()), len(maenner_mit_beruf(self.db)))
        self.assertEqual(zahlen[BERUFSGRUPPEN[1]]["Schulmeister"], 2)

    def test_nicht_verheiratete_eltern_bleiben_unverheiratet(self):
        """„non mariés“: Jacques Delmas und Perrette Balés, September 1737."""
        self.assertIn(("C1737b-13.2", "unverheiratet", "C1737b-13.3", "ehe"), self.db.bez)
        self.assertNotIn(("C1737b-13.2", "verheiratet", "C1737b-13.3", "ehe"), self.db.bez)


if __name__ == "__main__":
    unittest.main()
