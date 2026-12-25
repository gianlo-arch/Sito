"""Shot list. Frames are [start, end) on the 2880-frame master timeline."""
from config import FPS, TOTAL_FRAMES
from collections import namedtuple
Shot = namedtuple("Shot", "id start end kind title")

def s(i, a, b, kind, title):
    return Shot(i, round(a * FPS), round(b * FPS), kind, title)

SHOTS = [
 s("S01",   0.00,   4.00, "black", "Buio - tre scatti d'accendino"),
 s("S02",   4.00,   9.00, "3d", "Labbra, sigaretta, fiammifero"),
 s("S03",   9.00,  16.00, "3d", "Profilo a due piani in macchina"),
 s("S04",  16.00,  22.00, "3d", "La macchina sola contro il cimitero"),
 s("S05",  22.00,  25.00, "3d", "Banconote"),
 s("S06",  25.00,  27.00, "title", "Titolo"),
 s("S07",  27.00,  33.00, "3d", "Dall'interno della borsa"),
 s("S08",  33.00,  38.00, "3d", "La fotografia tagliata"),
 s("S09",  38.00,  44.00, "3d", "Rossetto nello specchietto"),
 s("S10",  44.00,  49.00, "3d", "Bianca indossa gli occhiali"),
 s("S11",  49.00,  56.00, "3d", "Il corteo"),
 s("S12A", 56.00,  59.50, "3d", "Lidia entra in campo dall'alto"),
 s("S12B", 59.50,  63.00, "3d", "La corsa, teleobiettivo"),
 s("S13A", 63.00,  64.75, "3d", "La vecchia smette di masticare"),
 s("S13B", 64.75,  66.25, "3d", "Un sopracciglio"),
 s("S13C", 66.25,  68.00, "3d", "La calza"),
 s("S13D", 68.00,  69.50, "3d", "La risata trattenuta"),
 s("S13E", 69.50,  71.00, "3d", "Gli occhi di Bianca dietro le lenti"),
 s("S14",  71.00,  76.00, "3d", "Lo svenimento - la scarpa"),
 s("S15",  76.00,  83.00, "3d", "Cambio di fuoco: Bianca / Alberto"),
 s("S16A", 83.00,  87.00, "3d", "Alberto contro il muro"),
 s("S16B", 87.00,  89.00, "3d", "Il fazzoletto, la fotografia cade"),
 s("S17",  89.00,  94.00, "3d", "La fotografia sul travertino"),
 s("S18",  94.00,  99.00, "3d", "La fotografia intera"),
 s("S19",  99.00, 106.00, "3d", "Due davanti al muro"),
 s("S20", 106.00, 112.00, "3d", "Bianca si toglie gli occhiali"),
 s("S21A",112.00, 115.25, "3d", "Il braccio"),
 s("S21B",115.25, 117.00, "3d", "Si allontanano"),
 s("S22", 117.00, 119.00, "3d", "Lidia apre un occhio"),
 s("S23", 119.00, 120.00, "black", "Buio - ritorna il tema"),
]
BY_ID = {x.id: x for x in SHOTS}
assert SHOTS[0].start == 0 and SHOTS[-1].end == TOTAL_FRAMES
assert all(a.end == b.start for a, b in zip(SHOTS, SHOTS[1:]))
