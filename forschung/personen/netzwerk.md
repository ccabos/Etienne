<!-- Automatisch erzeugt von werkzeuge/personendb.py – nicht von Hand ändern. -->

# Netzwerk

## Umkreis der Familie Cabos

Dicke Linie: Ehe. Pfeil: Verwandtschaft. Gestrichelt: Patenschaft, Zeugnis oder Beruf. „X → Vater → Y“ heißt: X ist Vater von Y. Gleiche Namen in zwei Kästen sind Absicht: Entweder nennt die Quelle zwei Personen, oder die Gleichsetzung ist nicht belegt.

```mermaid
graph LR
  n0["Etienne Prunes<br/><i>Meister-Wundarzt</i>"]
  n1["Claire Saint-Geniès"]
  n2["Jeanne Delpech"]
  n3["Raymond Rochin<br/><i>Vertreter des königlichen Prokurators</i>"]
  n4["Joseph Laëns<br/><i>Wundarzt</i>"]
  n5["Pierre Alauzet<br/><i>königlicher Notar</i>"]
  n6["Pierre Soulié<br/><i>Kaufmann</i>"]
  n7["Gisbert<br/><i>Prior</i>"]
  n8["Jean Teulières<br/><i>Großkaufmann</i>"]
  n9["Laurens Teulières"]
  n10["Lafond<br/><i>reformierter Pastor</i>"]
  n11["Anne Cabos"]:::cabos
  n12["Antoine Lacombe, königlicher Notar"]
  n13["[Vorname unbekannt] Cabos, † Cap-Français"]:::cabos
  n14["älterer Bruder Cabos („effigié“)"]:::cabos
  n15["[Vorname unbekannt] Cabos, verh. Larrieu"]:::cabos
  n16["Etienne Cabos<br/><i>Barbier, Zahnarzt, Parfümeur</i>"]:::cabos
  n17["Jean Cabos<br/><i>Kaufmann</i>"]:::cabos
  n18["Jeanne Fournier"]
  n19["Laurens Cabos<br/><i>Kaufmann</i>"]:::cabos
  n20["Marie Rey"]
  n21["Pierre Cabos"]:::cabos
  n22["Pierre Delpech in Caussade"]
  n23["Pierre Delpech auf Grenada"]
  n24["Pierre Lacombe<br/><i>Rechtskundiger</i>"]
  n25["Pierre Larrieu, Notar"]
  n26["M. oder A. Rey, unterschreibt 1771"]
  n0 -.->|"Pate"| n16
  n1 -.->|"Patin"| n16
  n2 -.->|"Patin"| n21
  n3 -.-|"Zeuge"| n19
  n4 -.-|"Zeuge"| n19
  n5 -.-|"Zeuge"| n19
  n6 -.-|"Zeuge"| n19
  n7 -.-|"Geistlicher"| n19
  n8 -->|"leiblicher Vetter"| n17
  n9 -->|"Vetter"| n17
  n10 -.-|"Geistlicher"| n17
  n12 -.-|"Notar"| n17
  n12 -->|"Vater"| n24
  n13 -->|"Bruder"| n16
  n14 -->|"älterer Bruder"| n16
  n15 -->|"wohl nahe Verwandte"| n11
  n15 -->|"wohl Ehefrau"| n25
  n17 ===|"verheiratet"| n18
  n19 -->|"Vater"| n11
  n19 -->|"Vater"| n16
  n19 -->|"Vater"| n17
  n19 ===|"verheiratet"| n20
  n19 -->|"Vater"| n21
  n20 -->|"Mutter"| n11
  n20 -->|"Mutter"| n16
  n20 -->|"Mutter"| n21
  n22 -.->|"Pate in Vertretung"| n21
  n22 -.-|"vertritt bei der Taufe"| n23
  n23 -.->|"Pate"| n21
  n24 -->|"blutsverwandt im 3. zum 3. Grad"| n11
  n24 ===|"verheiratet"| n11
  n24 -->|"Vetter"| n17
  n26 -->|"wohl Verwandte"| n11
  n26 -.-|"dieselbe? eher nicht"| n20
  classDef cabos fill:#7a1f1f,color:#fff,stroke:#4a0f0f
```

## Belege

| Von | Beziehung | Zu | Belege |
|---|---|---|---|
| Antoine Lacombe, königlicher Notar | Notar | Jean Cabos | S1760-1 |
| Antoine Lacombe, königlicher Notar | Vater | Pierre Lacombe | R1771-4 |
| Claire Saint-Geniès | Patin | Etienne Cabos | C1737-6 |
| Etienne Prunes | Pate | Etienne Cabos | C1737-6 |
| Gisbert | Geistlicher | Laurens Cabos | R1729-1 |
| Jean Cabos | verheiratet | Jeanne Fournier | C1797-4, S1760-1, S1760-2 |
| Jean Teulières | leiblicher Vetter | Jean Cabos | S1760-1 |
| Jeanne Delpech | Patin | Pierre Cabos | C1747-7 |
| Joseph Laëns | Zeuge | Laurens Cabos | R1729-1 |
| Lafond | Geistlicher | Jean Cabos | S1760-2 |
| Laurens Cabos | Vater | Anne Cabos | R1771-4 |
| Laurens Cabos | Vater | Etienne Cabos | C1737-6 |
| Laurens Cabos | Vater | Jean Cabos | S1760-1 |
| Laurens Cabos | verheiratet | Marie Rey | C1737-6, C1747-7, R1729-1, R1771-4 |
| Laurens Cabos | Vater | Pierre Cabos | C1747-7 |
| Laurens Teulières | Vetter | Jean Cabos | S1760-1 |
| M. oder A. Rey, unterschreibt 1771 | wohl Verwandte | Anne Cabos | R1771-4 |
| M. oder A. Rey, unterschreibt 1771 | dieselbe? eher nicht | Marie Rey | R1771-4 |
| Marie Rey | Mutter | Anne Cabos | R1771-4 |
| Marie Rey | Mutter | Etienne Cabos | C1737-6 |
| Marie Rey | Mutter | Pierre Cabos | C1747-7 |
| Pierre Alauzet | Zeuge | Laurens Cabos | R1729-1 |
| Pierre Delpech auf Grenada | Pate | Pierre Cabos | C1747-7 |
| Pierre Delpech in Caussade | Pate in Vertretung | Pierre Cabos | C1747-7 |
| Pierre Delpech in Caussade | vertritt bei der Taufe | Pierre Delpech auf Grenada | C1747-7 |
| Pierre Lacombe | verheiratet | Anne Cabos | R1771-4 |
| Pierre Lacombe | blutsverwandt im 3. zum 3. Grad | Anne Cabos | R1771-4 |
| Pierre Lacombe | Vetter | Jean Cabos | S1760-1 |
| Pierre Soulié | Zeuge | Laurens Cabos | R1729-1 |
| Raymond Rochin | Zeuge | Laurens Cabos | R1729-1 |
| [Vorname unbekannt] Cabos, verh. Larrieu | wohl nahe Verwandte | Anne Cabos | R1771-4 |
| [Vorname unbekannt] Cabos, verh. Larrieu | wohl Ehefrau | Pierre Larrieu, Notar | R1771-4 |
| [Vorname unbekannt] Cabos, † Cap-Français | Bruder | Etienne Cabos | S1908-9 |
| älterer Bruder Cabos („effigié“) | älterer Bruder | Etienne Cabos | S1907-1, S1908-11 |

## Verbindungen zwischen Familiennamen

| Name | Name | Art | Belege |
|---|---|---|---|
| Alauzet | Cabos | Zeuge oder Amt | R1729-1 |
| Cabos | Delpech | Patenschaft | C1747-7 |
| Cabos | Fournier / Fournié | Ehe | C1797-4, S1760-1, S1760-2 |
| Cabos | Gisbert | Zeuge oder Amt | R1729-1 |
| Cabos | Lacombe | Ehe, Verwandtschaft, Zeuge oder Amt | R1771-4, S1760-1 |
| Cabos | Lafon / Lafond | Zeuge oder Amt | S1760-2 |
| Cabos | Larrieu | Verwandtschaft | R1771-4 |
| Cabos | Laëns | Zeuge oder Amt | R1729-1 |
| Cabos | Prunes | Patenschaft | C1737-6 |
| Cabos | Rey | Ehe, Verwandtschaft | C1737-6, C1747-7, R1729-1, R1771-4 |
| Cabos | Rochin | Zeuge oder Amt | R1729-1 |
| Cabos | Saint-Geniès | Patenschaft | C1737-6 |
| Cabos | Soulié | Zeuge oder Amt | R1729-1 |
| Cabos | Teulières | Verwandtschaft | S1760-1 |
| Ailet | Mousset / Moysset | Ehe, Verwandtschaft | C1737-3 |
| Alguié | Lonjou | Verwandtschaft | C1797-6 |
| Andrieu | Miquel | Ehe, Verwandtschaft | C1737-5 |
| Audouy | Bernadou | Ehe, Verwandtschaft | C1737-7 |
| Aymard | Massip | Ehe, Verwandtschaft | C1737-1 |
| Bayol | Courtés | Verwandtschaft, Patenschaft | C1747-3 |
| Berbié | Bernadou | Patenschaft | C1737-7 |
| Bernadou | Durieu | Patenschaft | C1737-7 |
| Bernadou | Molinié | Patenschaft | C1737-7 |
| Bernadou | de Lanause | Patenschaft | C1737-7 |
| Blau | Perry | Ehe, Verwandtschaft | C1737-2 |
| Bonet | Bosc | Zeuge oder Amt | C1747-4 |
| Bonet | Delteil | Zeuge oder Amt | C1747-4 |
| Bonet | Fontalbe | Ehe, Verwandtschaft | C1747-4 |
| Bosc | Prunes | Zeuge oder Amt | C1747-5 |
| Bourdoncle | Gaifre | Patenschaft | C1747-6 |
| Bourdoncle | Miche | Patenschaft | C1747-6 |
| Bourdoncle | Sol | Ehe, Verwandtschaft | C1747-6 |
| Bourrel | Courtés | Patenschaft | C1747-3 |
| Calvet | Thuet | Arbeit | C1797-2 |
| Caors | Linon | Patenschaft | C1747-1 |
| Carrel | Petillan | Verwandtschaft, Patenschaft | R1771-6 |
| Catherines | Marcou | Ehe, Verwandtschaft | R1771-3 |
| Cavalié | Miquel | Patenschaft | C1737-5 |
| Cayla | Gaujeran | Ehe, Verwandtschaft | R1729-2 |
| Cayla | Mercadié | Patenschaft | R1729-2 |
| Cayrou | Miquel | Zeuge oder Amt | C1737-5 |
| Claret | Courtés | Ehe, Verwandtschaft | C1747-3 |
| Clement | Linon | Patenschaft | C1737-4 |
| Clement | de Lolmie | Arbeit | C1737-4 |
| Conte | Guibert | Verwandtschaft | C1797-5 |
| Coudene | Valade | Ehe, Verwandtschaft | C1797-1 |
| Couffignal | Souillé | Zeuge oder Amt | R1771-2 |
| Delbrel | Lacoste | Ehe, Verwandtschaft | R1771-5 |
| Delmas | Lacombe | Zeuge oder Amt | R1771-4 |
| Delpech | Vigois | Arbeit | S1908-7 |
| Delteil | Mousset / Moysset | Zeuge oder Amt | C1737-3 |
| Delteil | Prunes | Zeuge oder Amt | C1747-5 |
| Doulet | Petillan | Ehe, Verwandtschaft, Patenschaft | R1771-6 |
| Espanel | Lacombe | Zeuge oder Amt | R1771-4 |
| Fournier / Fournié | Fregevise | Verwandtschaft | S1760-1 |
| Fournier / Fournié | Teulières | Verwandtschaft | C1797-4 |
| Fournier / Fournié | Thuet | Verwandtschaft | S1760-1 |
| Gisbert | Lacombe | Zeuge oder Amt | R1771-4 |
| Grimal | Marcilhac | Patenschaft | C1747-2 |
| Grimal | Martin | Verwandtschaft | C1747-2 |
| Lacombe | Lafon / Lafond | Ehe, Verwandtschaft | R1771-4 |
| Lacombe | Larrieu | Zeuge oder Amt | R1771-4 |
| Lacoste | Loubradou | Zeuge oder Amt | R1771-5 |
| Lacoste | Serrières | Zeuge oder Amt | R1771-5 |
| Lescot | Souloumiac | Ehe, Verwandtschaft | C1797-3 |
| Linon | Queilles | Ehe, Verwandtschaft | C1737-4, C1747-1 |
| Linon | Rousset | Patenschaft | C1737-4 |
| Loubradou | Souillé | Ehe, Verwandtschaft | R1771-2 |
| Marcilhac | Martin | Ehe, Verwandtschaft | C1747-2 |
| Marcou | Serrières | Zeuge oder Amt | R1771-3 |
| Miquel | Queilles | Patenschaft | C1737-5 |
| Palmié | Rey | Verwandtschaft | S1908-10 |
| Palmié | Thuet | Verwandtschaft | S1907-2, S1908-2 |
| Perry | Pouselgues | Patenschaft | C1737-2 |
| Perry | Queilles | Patenschaft | C1737-2 |
| Petillan | Serrières | Zeuge oder Amt | R1771-6 |
| Serrières | Souillé | Zeuge oder Amt | R1771-2 |
