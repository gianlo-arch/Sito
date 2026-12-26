"""Shot list. Frames are [start, end) on the 2880-frame master timeline."""
from config import FPS, TOTAL_FRAMES
from collections import namedtuple
Shot = namedtuple("Shot", "id start end kind title")

def s(i, a, b, kind, title):
    return Shot(i, round(a * FPS), round(b * FPS), kind, title)

SHOTS = [
 s("S01",   0.00,   6.00, "3d", "L'occhio di Lidia: il provino"),
 s("S02",   6.00,  11.00, "3d", "Labbra, sigaretta, fiammifero"),
 s("S03",  11.00,  16.00, "3d", "Profilo a due piani in macchina"),
 s("S04",  16.00,  22.00, "3d", "La macchina sola davanti al cimitero"),
 s("S05",  22.00,  25.00, "3d", "Tre banconote"),
 s("S06",  25.00,  27.00, "title", "Titolo"),
 s("S07",  27.00,  32.25, "3d", "Dall'interno della borsetta"),
 s("S08",  32.25,  37.50, "3d", "La fotografia, tagliata"),
 s("S09",  37.50,  46.00, "3d", "Rossetto nello specchietto"),
 s("S10",  46.00,  49.75, "3d", "Bianca indossa gli occhiali"),
 s("S11",  49.75,  56.25, "3d", "Il corteo"),
 s("S12A", 56.25,  59.50, "3d", "Lidia irrompe"),
 s("S12B", 59.50,  63.00, "3d", "Aggrappata alla bara"),
 s("S13A", 63.00,  64.75, "3d", "L'anziana smette di masticare"),
 s("S13B", 64.75,  66.25, "3d", "Un sopracciglio"),
 s("S13C", 66.25,  68.00, "3d", "La calza"),
 s("S13D", 68.00,  69.50, "3d", "La risata trattenuta"),
 s("S13E", 69.50,  71.00, "3d", "Gli occhi di Bianca dietro le lenti"),
 s("S14",  71.00,  76.00, "3d", "Lo svenimento - la scarpa"),
 s("S15A", 76.00,  79.00, "3d", "Bianca; un uomo si allontana, fuori fuoco"),
 s("S15B", 79.00,  80.50, "3d", "Il riflesso negli occhiali di un'altra"),
 s("S15C", 80.50,  84.00, "3d", "La messa a fuoco sull'uomo"),
 s("S16",  84.00,  89.00, "3d", "Il muro, il fazzoletto, la fotografia cade"),
 s("S17",  89.00,  94.00, "3d", "La fotografia sul travertino"),
 s("S18",  94.00,  99.00, "3d", "La fotografia intera"),
 s("S19A",  99.00, 102.10, "3d", "Due schiene davanti al muro"),
 s("S19B", 102.10, 106.50, "3d", "Due visi che non si guardano"),
 s("S20", 106.50, 112.50, "3d", "Bianca si toglie gli occhiali"),
 s("S21A",112.50, 115.00, "3d", "Il braccio"),
 s("S21B",115.00, 117.00, "3d", "Si allontanano insieme"),
 s("S22", 117.00, 119.00, "3d", "Lidia apre un occhio"),
 s("S23", 119.00, 120.00, "black", "Nero - entra la musica"),
]
# The second cut (recut.py) adds an ending. Its scenes live after the end of the first cut, in their own time.
EXTRA = [
 s("E1", 130.00, 135.50, "3d", "Lidia sola con la bara"),
 s("E2", 140.00, 147.50, "3d", "Di nuovo in macchina"),
 s("E3", 150.00, 158.50, "3d", "L'occhio di Bianca"),
 s("E4",  85.25,  86.75, "3d", "La mano sul muro, con l'anello"),
 s("E5", 160.00, 161.25, "3d", "Mani di vecchia"),
 s("E6", 162.00, 163.25, "3d", "Mani di giovane"),
 s("E7",  34.75,  37.75, "3d", "Il dettaglio: una mano, un anello"),
 s("E8",  32.25,  37.75, "3d", "La fotografia tagliata: la mano"),
 s("E9",  94.00,  99.00, "3d", "La fotografia intera: di chi e' la mano"),
 # the third cut (recut3.py): the bait hurts the right person, and the widow gives up her place
 s("F7",  34.75,  37.75, "3d", "Il taglio, e una mano sulla spalla"),
 s("F8",  32.25,  37.75, "3d", "La fotografia tagliata"),
 s("F9",  94.00,  99.00, "3d", "La fotografia intera"),
 s("N1",  48.00,  56.50, "3d", "Il corteo con la banda"),
 s("N14", 48.00,  56.50, "3d", "Il corteo, visto dalle scarpe"),
 s("N2",  57.50,  60.50, "3d", "La grancassa si ferma a mezz'aria"),
 s("N3",  53.50,  59.50, "3d", "La corsa, vista da Dio"),
 s("N4", 225.00, 233.00, "3d", "Due visi, e in mezzo la ragazza"),
 s("N5", 235.00, 242.50, "3d", "Cinquantamila lire"),
 s("N6", 245.00, 249.00, "3d", "Alberto ride, poi no"),
 s("N7", 250.00, 255.50, "3d", "Due profili contro la pietra"),
 s("N8", 260.00, 266.00, "3d", "Il posto della vedova"),
 s("N9", 270.00, 274.00, "3d", "La fila, per abitudine"),
 s("N10", 275.00, 279.50, "3d", "Le mani"),
 s("N11", 285.00, 290.00, "3d", "L'ultima della fila"),
 s("N12", 295.00, 303.00, "3d", "Quello e' il vedovo"),
 s("N13", 72.80,  74.50, "3d", "La mazza cade"),
]
BY_ID = {x.id: x for x in SHOTS + EXTRA}
assert SHOTS[0].start == 0 and SHOTS[-1].end == TOTAL_FRAMES
assert all(a.end == b.start for a, b in zip(SHOTS, SHOTS[1:]))
