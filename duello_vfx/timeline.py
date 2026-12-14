"""Tempi di «Il duello del vento» (VFX), versione da 90 s: una sola mappa per scena, post e musica.

La versione da 60 s resta il riferimento per la recitazione: T(vecchio_frame) dà il frame nuovo.
Le attese (campo lungo, occhi, mano, montaggio) si allungano; l'azione (lampo, sparo, caduta,
arma abbassata) resta in tempo reale, con lo stesso scarto di frame.
"""
FPS = 24
N_FRAMES = 2160          # 90 s

_KN = [(1, 1), (120, 168), (121, 169), (264, 408), (265, 409), (360, 528), (361, 529), (600, 816),
       (601, 817), (840, 1104), (841, 1105), (1032, 1392), (1033, 1393), (1200, 1752), (1201, 1753),
       (1345, 1897), (1380, 2064), (1440, 2160)]


def T(old):
    """frame della versione da 60 s -> frame della versione da 90 s (lineare a tratti)"""
    for (a, A), (b, B) in zip(_KN, _KN[1:]):
        if a <= old <= b:
            return int(round(A + (old - a) * (B - A) / max(1, b - a)))
    return int(round(old - _KN[-1][0] + _KN[-1][1]))


def sec(frame):
    """frame (da 1) -> secondi"""
    return (frame - 1) / FPS


SHOTS = [
    ("S0_alba", 1, 168, "dal sole al deserto, i due puntini"),
    ("S1_campo", 169, 408, "campo lunghissimo, sole tra i due"),
    ("S1b_raso", 409, 528, "raso terra tra le gambe, raffica e rotolacampo"),
    ("S2_occhiA", 529, 816, "occhi dello straniero"),
    ("S3_occhiB", 817, 1104, "occhi del bandito, sudore"),
    ("S4_mano", 1105, 1392, "la mano sopra la fondina"),
    ("S5_montaggio", 1393, 1752, "montaggio che accelera con la musica"),
    ("S6_lampo", 1753, 1758, "lampo bianco (post)"),
    ("S7_bang", 1759, 1824, "lo sparo verso la camera"),
    ("S8_caduta", 1825, 2064, "campo lungo: il bandito cade, il vento"),
    ("S9_nero", 2065, 2160, "nero, la musica si spegne"),
]
R = {k.split("_")[0]: (a, b) for k, a, b, _ in SHOTS}

F_FLASH = T(1201)        # 1753
F_SHOT = T(1207)         # 1759
F_B_FALL = T(1287)
F_B_GROUND = T(1306)
F_HAT = T(1299)
F_LOWER = (T(1300), T(1345))


def _montage(a=R["S5"][0], b=R["S5"][1], first=54.0, ratio=0.86, shortest=5):
    """tagli sempre più ravvicinati: 54 frame, poi -14% a ogni taglio, fino a 5"""
    cuts, f, d = [], a, first
    while f <= b:
        cuts.append(f)
        f += max(shortest, int(round(d)))
        d *= ratio
    if b + 1 - cuts[-1] < shortest:
        cuts.pop()
    return cuts


MONTAGE_CUTS = _montage()
MONTAGE_ORDER = ("occhiA", "occhiB", "manoA", "manoB")   # ciclo delle inquadrature del montaggio


def montage_shot(i):
    return MONTAGE_ORDER[i % len(MONTAGE_ORDER)]


if __name__ == "__main__":
    print("tagli del montaggio:", MONTAGE_CUTS, len(MONTAGE_CUTS))
    print({k: (a, b, round(sec(a), 2)) for k, (a, b) in R.items()})
    print("lampo", F_FLASH, sec(F_FLASH), "sparo", F_SHOT, sec(F_SHOT), "a terra", F_B_GROUND, sec(F_B_GROUND))
