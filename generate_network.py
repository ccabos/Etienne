#!/usr/bin/env python3
"""Generate the network chart around the Cabos family of Caussade as a PNG.

People are placed by region (left to right: Caribbean, Caussade, Holland and
Prussia) and by the year in which they enter the story (top to bottom).
Solid lines are documented, dashed lines are conjecture.
The evidence for every link is in forschung/personen/netzwerk.md.

Produces two language variants:
  docs/images/netzwerk-caussade.png     (German, also used in the PDF)
  docs/images/netzwerk-caussade-en.png  (English)
"""

import os
from html import escape

import cairosvg
from PIL import ImageFont

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")
FONT_DIR = "/usr/share/fonts/truetype/liberation/LiberationSerif-"
FONT = "Liberation Serif, Georgia, serif"

PAPER = "#fbf7ee"
INK = "#3a2c1e"
SOFT = "#6f5c46"
HAIR = "#d9cdb4"
CABOS = "#a32424"   # the Cabos family
TRADE = "#c07a1a"   # trade and letters

W, H = 1280, 1626
NAME, SMALL = 21, 16.5
LINE = 20           # line height of the small text

X_CARIB, X_SPINE, X_LIFE, X_PALMIE = 95, 520, 930, 1252
X_LEFT, X_RIGHT = X_SPINE - 24, X_SPINE + 24   # text edges beside the family line
Y = {1686: 178, 1729: 262, 1734: 412, 1737: 532, 1739: 640, 1747: 716, 1760: 822, 1764: 990,
     1766: 1072, 1769: 1162, 1771: 1262, 1780: 1368, 1793: 1480}

T = {
    "de": {
        "file": "netzwerk-caussade.png",
        "title": "Von der Karibik bis Berlin: das Netz der Familie Cabos",
        "cols": ["Karibik", "Caussade und Réalville", "Holland und Preußen"],
        "years": {1686: "1686", 1729: "1729", 1734: "1734", 1737: "1737", 1739: "1739", 1747: "1747", 1760: "1760", 1764: "1764",
                  1766: "1766", 1769: "1769", 1771: "1771/72", 1780: "1780", 1793: "1793"},
        "parents": ["Kaufmann, 1771 „bourgeois“; sie aus Réalville"],
        "wit_head": "Trauzeugen",
        "wit": ["Raymond Rochin, Vertreter", "des königlichen Prokurators", "Joseph Laëns, Wundarzt",
                "Pierre Alauzet, Notar", "Pierre Soulié, Kaufmann"],
        "sister": "wohl seine Schwester",
        "advocate": ["Sohn Pierre, * 1737, † 1738. Er ist", "Advokat; wohl 1743 ohne kirchliche",
                     "Ehren begraben"],
        "farm": ["Pachthof in Saint-Sernin", "gehört 1734 einem „Sieur Cabos“,", "am ehesten Laurens"],
        "parish": "dieselbe Pfarrei", "related": "verwandt",
        "doctor": ["Thomas Palmié", "Arzt in Caussade; sein Hof", "ist wohl das Gut Campieu.",
                   "1741 ist wohl der Berliner", "Pate bei seinem Sohn."],
        "elder": ["älterer Bruder", "vor 1737 geboren;", "in Caussade im Bildnis", "gehängt, Jahr unbekannt"],
        "etienne": ["Etienne Cabos", "getauft am 10. Juli"],
        "god": ["Paten", "Etienne Prunes, Wundarzt", "Claire Saint-Geniès"],
        "jacques": ["Perückenmacher in Caussade; Taufe", "der Tochter Jeanne 1739"],
        "pierre": ["Pierre Cabos", "getauft am 1. November", "Patin: Jeanne Delpech"],
        "delpech": ["Pierre Delpech", "lebt auf Grenada; Pate"],
        "jean": ["Kaufmann; protestantisch getraut", "Vettern: Laurens und Jean Teulières, P. Lacombe"],
        "boudet": ["Kaufmann; sie bringt 16.000 Livres mit"],
        "antoine": ["Antoine Thuet", "Onkel der Braut; auch", "seine Frau: J. Fournier"],
        "thomas": ["Thomas Thuet", "Weinhändler; 1766", "beim Onkel in Berlin"],
        "brothers": "Brüder", "letters": "Briefe",
        "jthuet": ["Jean Thuet", "Laden in Cap-Français", "ab 1764"],
        "dead": ["ein Bruder Cabos", "† 11. Dezember 1769", "im Hospital von", "Cap-Français"],
        "same": "derselbe?",
        "anne": ["in Réalville; er ist Sohn", "des Notars Antoine Lacombe.", "Anne: * 1742, Pate J. Darquier"],
        "larrieu": ["Marthe Cabos", "Frau des Notars Pierre Larrieu", "in Réalville; * um 1730, † 1804"],
        "stettin": ["Stettin; er ist preußischer Soldat"],
        "rotterdam": ["Rotterdam", "Etienne wird Bürger. Schon 1753", "leben hier Leute aus dem Raum",
                      "Caussade: Boudet, Dumas."],
        "charles": ["Charles Emmanuel Cabos", "jüngster Sohn, getauft in Berlin"],
        "agnes": ["Agnes Palmié geb. Rauch", "seine Patin"],
        "pal1": ["Antoine Palmié", "Apotheker in Berlin, aus Caussade"],
        "pal2": ["Jean-Michel Palmié", "Neffe, ab etwa 1730 in Berlin;", "Weinhändler, † 1771"],
        "pal3": ["Antoine-Thomas Palmié", "sein Sohn, † 1811"],
        "legend": ["Familie Cabos", "Verwandtschaft und Heirat", "Patenschaft, Trauzeugen",
                   "Handel, Briefe, Landbesitz", "gestrichelt: vermutet, nicht belegt"],
        "source": ["Quellen: Kirchenbücher Caussade 1737 bis 1742 und 1747, Réalville 1729, 1767 und 1771, Saint-Sernin de Montevols 1734 und 1736; Sterberegister Réalville 1804;",
                   "Auszug Heirat 1760; Liste der Eheverträge 1764; Taufe Berlin 1793; Bulletin archéologique 1907; Galabert/Boscus, La Ville de Caussade, 1908. Stand: Januar 2027."],
    },
    "en": {
        "file": "netzwerk-caussade-en.png",
        "title": "From the Caribbean to Berlin: the network of the Cabos family",
        "cols": ["Caribbean", "Caussade and Réalville", "Holland and Prussia"],
        "years": {1686: "1686", 1729: "1729", 1734: "1734", 1737: "1737", 1739: "1739", 1747: "1747", 1760: "1760", 1764: "1764",
                  1766: "1766", 1769: "1769", 1771: "1771/72", 1780: "1780", 1793: "1793"},
        "parents": ["merchant, “bourgeois” by 1771; she from Réalville"],
        "wit_head": "Marriage witnesses",
        "wit": ["Raymond Rochin, deputy of", "the royal prosecutor", "Joseph Laëns, surgeon",
                "Pierre Alauzet, notary", "Pierre Soulié, merchant"],
        "sister": "probably his sister",
        "advocate": ["son Pierre, * 1737, † 1738; he is", "a lawyer, probably buried without",
                     "church honours in 1743"],
        "farm": ["Farm in Saint-Sernin", "owned in 1734 by a “Sieur Cabos”,", "most likely Laurens"],
        "parish": "same parish", "related": "related",
        "doctor": ["Thomas Palmié", "doctor in Caussade; his farm", "is probably the Campieu estate.",
                   "In 1741 the Berlin Palmié is", "probably his son's godfather."],
        "elder": ["elder brother", "born before 1737;", "hanged in effigy in", "Caussade, year unknown"],
        "etienne": ["Etienne Cabos", "baptised on 10 July"],
        "god": ["Godparents", "Etienne Prunes, surgeon", "Claire Saint-Geniès"],
        "jacques": ["wigmaker in Caussade; daughter", "Jeanne baptised in 1739"],
        "pierre": ["Pierre Cabos", "baptised on 1 November", "godmother: J. Delpech"],
        "delpech": ["Pierre Delpech", "lives on Grenada; godfather"],
        "jean": ["merchant; Protestant wedding", "cousins: Laurens and Jean Teulières, P. Lacombe"],
        "boudet": ["merchant; she brings 16,000 livres"],
        "antoine": ["Antoine Thuet", "the bride's uncle; his", "wife: also J. Fournier"],
        "thomas": ["Thomas Thuet", "wine merchant; 1766", "with his uncle in Berlin"],
        "brothers": "brothers", "letters": "letters",
        "jthuet": ["Jean Thuet", "shop in Cap-Français", "from 1764"],
        "dead": ["a Cabos brother", "† 11 December 1769", "in the hospital of", "Cap-Français"],
        "same": "the same?",
        "anne": ["in Réalville; he is the son", "of the notary Antoine Lacombe.", "Anne: * 1742, godfather J. Darquier"],
        "larrieu": ["Marthe Cabos", "wife of the notary Pierre Larrieu", "in Réalville; * c. 1730, † 1804"],
        "stettin": ["Stettin; he is a Prussian soldier"],
        "rotterdam": ["Rotterdam", "Etienne becomes a citizen.", "People from the Caussade area live",
                      "here by 1753: Boudet, Dumas."],
        "charles": ["Charles Emmanuel Cabos", "youngest son, baptised in Berlin"],
        "agnes": ["Agnes Palmié née Rauch", "his godmother"],
        "pal1": ["Antoine Palmié", "apothecary in Berlin, from Caussade"],
        "pal2": ["Jean-Michel Palmié", "nephew, in Berlin from about 1730;", "wine merchant, † 1771"],
        "pal3": ["Antoine-Thomas Palmié", "his son, † 1811"],
        "legend": ["Cabos family", "kinship and marriage", "godparents, witnesses",
                   "trade, letters, land", "dashed: conjecture, not documented"],
        "source": ["Sources: parish registers Caussade 1737 to 1742 and 1747, Réalville 1729, 1767 and 1771, Saint-Sernin de Montevols 1734 and 1736; death register Réalville 1804;",
                   "extract of the 1760 marriage; list of marriage contracts 1764; Berlin baptism 1793; Bulletin archéologique 1907; Galabert/Boscus, La Ville de Caussade, 1908. As of January 2027."],
    },
}


def width(text, size, style="Regular"):
    return ImageFont.truetype(f"{FONT_DIR}{style}.ttf", 200).getlength(text) * size / 200


class Chart:
    def __init__(self):
        self.lines, self.texts = [], []

    def text(self, x, y, s, size=SMALL, fill=SOFT, anchor="start", italic=False):
        self.texts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{" font-style=\"italic\"" if italic else ""}>{escape(s)}</text>')

    def person(self, x, y, rows, anchor="start"):
        """Name in ink, notes below in softer ink. Returns left and right edge of the name."""
        self.text(x, y, rows[0], NAME, INK, anchor)
        for i, row in enumerate(rows[1:], 1):
            self.text(x, y + i * LINE, row, anchor=anchor)
        w = width(rows[0], NAME)
        return (x, x + w) if anchor == "start" else (x - w, x)

    def couple(self, x, y, a, b, notes):
        """Two names joined by the genealogical marriage sign (two rings)."""
        self.text(x, y, a, NAME, INK)
        r = x + width(a, NAME) + 10
        for cx in (r + 6, r + 14):
            self.texts.append(f'<circle cx="{cx:.1f}" cy="{y - 7}" r="6" fill="none" stroke="{INK}" stroke-width="1.4"/>')
        self.text(r + 30, y, b, NAME, INK)
        for i, row in enumerate(notes, 1):
            self.text(x, y + i * LINE, row)
        return r + 30, r + 30 + width(b, NAME)

    def link(self, d, color=SOFT, w=1.5, dash=None, halo=True):
        if halo:   # gap where a line passes over another one
            self.lines.append(f'<path d="{d}" fill="none" stroke="{PAPER}" stroke-width="{w + 7}"/>')
        style = f' stroke-dasharray="{dash}"' if dash else ""
        self.lines.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" '
                          f'stroke-linejoin="round" stroke-linecap="{"round" if dash == DOTS else "butt"}"{style}/>')

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
                f'<rect width="{W}" height="{H}" fill="{PAPER}"/>' + "".join(self.lines + self.texts) + "</svg>")


DOTS, DASH, FAM = "0.1 6", "8 6", 3.2


def build(lang):
    t, c = T[lang], Chart()
    mid = lambda year: Y[year] - 7      # height of a link that meets a name

    c.text(28, 48, t["title"], 32, INK)
    for x, head in zip((X_CARIB, X_SPINE, X_PALMIE - 12), t["cols"]):
        c.text(x, 112, head, 23, SOFT, {X_CARIB: "start", X_SPINE: "middle"}.get(x, "end"), italic=True)
    c.link(f"M28 126H{W - 28}", HAIR, 1.2, halo=False)
    for year, label in t["years"].items():
        c.text(28, Y[year], label.split("/")[0], SMALL, SOFT)
        if "/" in label:
            c.text(28, Y[year] + LINE, "/" + label.split("/")[1], SMALL, SOFT)

    # Cabos family line: parents at the top, one branch per child
    a, b = "Laurens Cabos", "Marie Rey"
    x0 = X_SPINE - (width(a, NAME) + 40 + width(b, NAME)) / 2
    _, par_r = c.couple(x0, Y[1729], a, b, [])
    c.text(X_SPINE, Y[1729] + LINE, t["parents"][0], anchor="middle")
    c.link(f"M{X_SPINE} {Y[1729] + 32}V{mid(1771) + FAM / 2}", CABOS, FAM, halo=False)

    # 1729 witnesses
    x = 700
    c.link(f"M{par_r + 10:.0f} {mid(1729)}H{x - 10}", SOFT, 2.4, DOTS)
    c.text(x, Y[1729] - 2, t["wit_head"], italic=True)
    for i, row in enumerate(t["wit"], 1):
        c.text(x + (14 if i == 2 else 0), Y[1729] - 2 + i * LINE, row)

    # 1734 Laurens' probable sister and her husband, the farm and its neighbour
    a, b = "Jeanne Cabos", "Jean Teulières"
    x = X_LEFT - max(width(a, NAME) + 40 + width(b, NAME), *(width(row, SMALL) for row in t["advocate"]))
    c.couple(x, Y[1734], a, b, t["advocate"])
    c.link(f"M{x0 - 10:.0f} {mid(1729)}H{x + 40:.0f}V{Y[1734] - 24}", CABOS, 2, "5 4", halo=False)
    c.text(x + 52, (Y[1729] + Y[1734]) / 2, t["sister"], italic=True)
    c.link(f"M{X_SPINE + 2} {mid(1734)}H{X_RIGHT - 4}", CABOS, 2, "5 4", halo=False)
    _, farm_r = c.person(X_RIGHT, Y[1734], t["farm"])
    x = 868
    c.link(f"M{farm_r + 10:.0f} {mid(1734)}H{x - 10}", TRADE, 2.4)
    c.text((farm_r + x) / 2, Y[1734] - 17, t["parish"], anchor="middle", italic=True)
    _, doc_r = c.person(x, Y[1734], t["doctor"])
    c.link(f"M{doc_r + 10:.0f} {mid(1734)}H{X_PALMIE - 2}", SOFT, 1.5, DASH, halo=False)
    c.text((doc_r + X_PALMIE) / 2, Y[1734] - 17, t["related"], anchor="middle", italic=True)

    # 1737 elder brother, Etienne, godparents
    branch = lambda year, x, **k: c.link(f"M{X_SPINE} {mid(year)}H{x}", CABOS, FAM, halo=False, **k)
    branch(1737, X_LEFT + 6)
    branch(1737, X_RIGHT - 6)
    eld_l, _ = c.person(X_LEFT, Y[1737], t["elder"], "end")
    _, et_r = c.person(X_RIGHT, Y[1737], t["etienne"])
    x = 722
    c.link(f"M{et_r + 10:.0f} {mid(1737)}H{x - 10}", SOFT, 2.4, DOTS)
    c.text(x, Y[1737], t["god"][0], italic=True)
    for i, row in enumerate(t["god"][1:], 1):
        c.text(x, Y[1737] + i * LINE, row)

    # 1739 Jacques Thuet and his wife, a Palmié
    _, jp_r = c.couple(566, Y[1739], "Jacques Thuet", "Demoiselle Palmié", t["jacques"])

    # 1747 Pierre and his godfather on Grenada
    branch(1747, X_LEFT + 6)
    pi_l, _ = c.person(X_LEFT, Y[1747], t["pierre"], "end")
    _, de_r = c.person(X_CARIB, Y[1747], t["delpech"])

    # 1760 Jean, Jeanne Fournier and the Thuet family
    branch(1760, X_RIGHT - 6)
    jf_l, jf_r = c.couple(X_RIGHT, Y[1760], "Jean Cabos", "Jeanne Fournier", t["jean"])
    x_th = 748
    c.link(f"M{jf_r + 10:.0f} {mid(1760)}H{x_th + 150}V{Y[1760] + 65}H{x_th + width(t['antoine'][0], NAME) + 10:.0f}")
    c.person(x_th, Y[1760] + 72, t["antoine"])

    # 1764 Jeanne Thuet, probably of the same family, marries a Boudet
    for y1, y2 in ((Y[1760] + 121, Y[1764] - 22), (Y[1764] + LINE + 9, Y[1766] - 22)):
        c.link(f"M{x_th + 30} {y1}V{y2}", SOFT, 1.5, "7 5")
    a, b = "Jacques Boudet", "Jeanne Thuet"
    c.couple(x_th - 40 - width(a, NAME), Y[1764], a, b, t["boudet"])

    # 1766 the Thuet brothers and the Palmié firm
    _, tt_r = c.person(x_th, Y[1766], t["thomas"])
    _, jt_r = c.person(X_CARIB, Y[1766], t["jthuet"])

    # 1769 the brother who died at Cap-Français
    _, dead_r = c.person(X_CARIB, Y[1769], t["dead"])
    branch(1769, dead_r + 10)

    # links that cross the family line or each other are drawn after it
    c.link(f"M{eld_l - 10:.0f} {mid(1737)}H308V{mid(1769) - 5}", SOFT, 1.5, DASH)
    c.text(316, (Y[1760] + Y[1766]) / 2 - 20, t["same"], italic=True)
    c.link(f"M{de_r + 10:.0f} {mid(1747)}H{pi_l - 10:.0f}", SOFT, 2.4, DOTS)
    c.link(f"M{jt_r + 10:.0f} {mid(1766)}H{x_th - 10}")
    c.text(620, Y[1766] - 15, t["brothers"], italic=True)

    # 1771 Anne, and Marthe, who signs her marriage entry as "Cabos de Larrieu"
    branch(1771, X_RIGHT - 6)
    c.couple(X_RIGHT, Y[1771], "Anne Cabos", "Pierre Lacombe", t["anne"])
    branch(1771, X_LEFT + 6)
    c.person(X_LEFT, Y[1771], t["larrieu"], "end")

    # Etienne's way: Caussade - Stettin - Rotterdam - Berlin
    y1 = Y[1737] + 62
    c.link(f"M{X_RIGHT + 40} {Y[1737] + LINE + 10}V{y1 - 12}q0 12 12 12H{X_LIFE - 14}q14 0 14 14V{mid(1793)}h12", CABOS, FAM)
    x = X_LIFE + 20
    for year in (1771, 1780):
        c.link(f"M{X_LIFE} {mid(year)}h12", CABOS, FAM, halo=False)
    c.couple(x, Y[1771], "Etienne", "Justine Siercken", t["stettin"])
    c.person(x, Y[1780], t["rotterdam"])
    c.person(x, Y[1793], t["charles"])

    # Palmié family
    xp = X_PALMIE - 12
    c.person(xp, Y[1686], t["pal1"], "end")
    c.person(xp, Y[1729], t["pal2"], "end")
    p3_l, _ = c.person(xp, Y[1766], t["pal3"], "end")
    y_ag = Y[1793] + 62
    ag_l, _ = c.person(xp, y_ag, t["agnes"], "end")
    c.link(f"M{xp + 4} {mid(1686)}H{X_PALMIE}V{mid(1766)}H{xp + 4}", halo=False)
    c.link(f"M{xp + 4} {mid(1729)}H{X_PALMIE}", halo=False)
    c.link(f"M{X_PALMIE} {mid(1766)}V{y_ag - 7}H{xp + 4}", SOFT, 1.5, DASH, halo=False)
    c.link(f"M{ag_l - 8:.0f} {y_ag - 7}H{x + 24}V{Y[1793] + LINE + 9}", SOFT, 2.4, DOTS, halo=False)
    c.link(f"M{tt_r + 10:.0f} {mid(1766)}H{p3_l - 10:.0f}", TRADE, 2.4)
    c.text(X_LIFE + 14, Y[1766] - 17, t["letters"], italic=True)
    c.link(f"M{jp_r + 10:.0f} {mid(1739)}H{X_PALMIE - 2}", SOFT, 1.5, DASH)
    c.text((X_LIFE + X_PALMIE) / 2, Y[1739] - 17, t["related"], anchor="middle", italic=True)

    # legend
    x, y = X_RIGHT, Y[1780] + 12
    styles = [(CABOS, FAM, None), (SOFT, 1.5, None), (SOFT, 2.4, DOTS), (TRADE, 2.4, None), (SOFT, 1.5, DASH)]
    for (color, w, dash), label in zip(styles, t["legend"]):
        c.link(f"M{x} {y - 5}h52", color, w, dash, halo=False)
        c.text(x + 66, y, label)
        y += 27
    for i, row in enumerate(t["source"]):
        c.text(28, H - 36 + i * 19, row, 14.5)
    return c.svg()


def main():
    for lang, t in T.items():
        out = os.path.join(DOCS, "images", t["file"])
        cairosvg.svg2png(bytestring=build(lang).encode("utf-8"), write_to=out, output_width=W * 2)
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
