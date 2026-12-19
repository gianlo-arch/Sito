"""«Primavera di piombo» — sceneggiatura tecnica, unica fonte di verità.

La usano sia la scena Blender (camere, tempi, continuità) sia Vortice Studio
(prompt, riferimenti personaggio, controllo di profondità).
Tempi in secondi sulla linea del tempo del film (durata 118,8 s).
"""

FPS = 16          # frequenza nativa di Wan
DURATION = 118.8

STYLE = (
    "live-action cinematic film still, photorealistic, shot on 35mm anamorphic Kodak film, "
    "real actors, natural skin texture, 1970s Italian crime film, Spaghetti-western framing, "
    "dramatic chiaroscuro, sun blades through the window with floating dust, shallow depth of field, "
    "warm amber color grade with saturated reds and yellows, film grain, halation on highlights, "
    "anamorphic lens flare, vignette, Florence 1975"
)
NEGATIVE = (
    "hat, cap, beard on Zeffiro, two barmen, duplicate person, anime, manga, cartoon, animation, illustration, drawing, painting, comic book, caricature, cel shading, "
    "3d render, cgi, video game, plastic skin, doll, wax figure, oversaturated, "
    "text, subtitles, letters, captions, watermark, logo, signature, blurry, low quality, "
    "deformed face, asymmetric eyes, extra fingers, bad hands, fused fingers, extra limbs, "
    "modern objects, smartphone, static image, jpeg artifacts"
)

CHAR = {
    "zeffiro": "Zeffiro, a thin pale 30-year-old Italian man with thick black curly hair and long sideburns, "
               "clean-shaven with no moustache, bareheaded with no hat, powder-blue 1970s suit with wide lapels, electric-blue shirt with a huge pointed collar",
    "mercurio": "Mercurio, a 40-year-old man with slicked-back black hair and a thin moustache, gold teardrop "
                "aviator sunglasses with smoky mirrored lenses, burgundy red leather jacket, black turtleneck",
    "sandro": "Sandro, a 60-year-old barman with a big grey walrus moustache and a clean-shaven chin with no beard, round tortoiseshell glasses, white shirt "
              "with rolled-up sleeves, black waistcoat, long white apron",
    "flora": "Flora, a 28-year-old woman with long wavy copper-red hair braided with tiny pink flowers, pale "
             "freckled skin, red lips, cream-colored 1970s dress printed with Renaissance flowers",
}
SET = ("inside Bar Primavera, a 1970s Florentine café: counter with red stools, mirrors and liquor bottles, "
       "sea-foam green tiles, back wall painted with a dark and gold orange-grove mural, glowing jukebox "
       "with a red record, warm blade of sunlight with floating dust from the window")

# Ritratti di riferimento (generati una volta, poi passati a VACE per la coerenza)
REFS = {
    "zeffiro": CHAR["zeffiro"] + ", smoking a cigarette, full body, standing, neutral pose",
    "mercurio": CHAR["mercurio"] + ", full body, standing, arms crossed",
    "sandro": CHAR["sandro"] + ", holding a glass and a white cloth, full body, standing",
    "flora": CHAR["flora"] + ", holding an open mother-of-pearl seashell full of pearls, full body, standing",
}

# Battute: solo sottotitoli (nessuna voce sintetica)
LINES = [
    (17.3, 20.9, "ZEFFIRO", "Sai come lo chiamano il Guglielmo Tell, in America?"),
    (21.1, 21.7, "MERCURIO", "Sentiamo."),
    (21.7, 24.2, "ZEFFIRO", "Il Cavaliere Solitario."),
    (24.4, 25.9, "ZEFFIRO", "Solitario un corno…"),
    (26.0, 27.4, "ZEFFIRO", "…c'aveva sempre il compare."),
    (27.5, 31.0, "ZEFFIRO (f.c.)", "E il compare non lo guarda mai nessuno."),
    (44.6, 47.2, "FLORA", "Le perle ci sono tutte,"),
    (47.3, 50.5, "FLORA", "…ma uno di voi ha cantato."),
    (57.3, 60.0, "ZEFFIRO", "Io canto solo sotto la doccia."),
    (65.0, 67.0, "FLORA (f.c.)", "Uno…"),
    (70.0, 71.8, "FLORA (f.c.)", "Due."),
    (74.8, 76.8, "FLORA", "Tre."),
    (92.4, 95.0, "SANDRO", "Il caffè lo offre la casa."),
    (105.5, 107.8, "ZEFFIRO", "Il compare."),
    (108.3, 110.0, "MERCURIO", "Il compare."),
]

# Punti chiave della scena (metri, Z in alto). Visto dal bancone: Zeffiro a destra, Mercurio a sinistra.
ZH = (3.2, -0.3, 1.20)    # testa di Zeffiro (seduto)
MH = (3.2, 1.3, 1.20)     # testa di Mercurio (seduto)
SH = (-4.6, 1.0, 1.66)    # testa di Sandro (dietro il bancone)
FH = (-3.4, 2.5, 1.50)    # testa di Flora sull'ultimo sgabello
TABLE = (3.2, 0.5, 0.76)

def S(id, t0, t1, desc, prompt, refs=(), cam=None, control=True, kind="gen", src=None, cscale=0.85):
    return dict(id=id, t0=t0, t1=t1, desc=desc, prompt=prompt, refs=list(refs), cam=cam,
                control=control, kind=kind, src=src, cscale=cscale)

def C(loc0, target0, lens, loc1=None, target1=None, roll0=0.0, roll1=0.0, lens1=None):
    return dict(loc0=loc0, loc1=loc1 or loc0, target0=target0, target1=target1 or target0,
                lens0=lens, lens1=lens1 or lens, roll0=roll0, roll1=roll1)

SHOTS = [
    S("s01", 0.0, 3.0, "Dettaglio juke-box: gira il disco rosso, la puntina cala. Dolly-in.",
      "extreme close-up of a vintage jukebox turntable, a red vinyl record spinning, the tonearm needle slowly "
      "lowering onto the record, dust in the light, chrome and colored plastic reflections, slow dolly-in",
      cam=C((1.5, 2.25, 1.08), (1.5, 3.15, 0.95), 60, loc1=(1.5, 2.6, 1.02)), control=False),
    S("title", 3.0, 7.0, "Titolo su nero PRIMAVERA DI PIOMBO", "", kind="title"),
    S("s03", 7.0, 10.0, "Campo medio del bar, pistole sul tavolo, fumo, lama di luce. Didascalia «Firenze, 1975.»",
      f"medium wide shot {SET}; at a small table by the window two men sit facing each other: "
      f"{CHAR['zeffiro']} smoking, and {CHAR['mercurio']}; two revolvers lie on the table next to espresso cups, "
      "cigarette smoke curling in the sunbeam, slow push-in",
      refs=("zeffiro", "mercurio"),
      cam=C((-2.6, -3.1, 1.7), (3.0, 0.6, 1.0), 28, loc1=(-1.8, -2.5, 1.62))),
    S("s04", 10.0, 12.0, "PP Zeffiro che fuma, juke-box sfocato (bokeh)",
      f"close-up of {CHAR['zeffiro']} smoking, exhaling smoke, sitting at a café table, background out of focus "
      "with pulsing warm bokeh lights of a jukebox", refs=("zeffiro",),
      cam=C((3.45, 0.75, 1.24), ZH, 85), control=True, cscale=0.5),
    S("s05", 12.0, 14.0, "Controcampo Mercurio impassibile",
      f"close-up of {CHAR['mercurio']}, impassive, motionless, the café reflected in his mirrored lenses",
      refs=("mercurio",), cam=C((2.95, 0.25, 1.24), MH, 85), control=True, cscale=0.5),
    S("s06", 14.0, 17.3, "Campo medio con Sandro che asciuga un bicchiere sullo sfondo",
      f"medium shot {SET}; the two men at the table in the foreground, in the background behind the counter "
      f"{CHAR['sandro']} slowly drying a glass with a cloth", refs=("zeffiro", "mercurio", "sandro"),
      cam=C((4.6, -1.6, 1.4), (-1.0, 1.4, 1.2), 32)),
    S("s07", 17.3, 20.8, "MPP Zeffiro che parla, fumo",
      f"medium close-up of {CHAR['zeffiro']} talking animatedly with a cigarette between his fingers, smoke",
      refs=("zeffiro",), cam=C((3.5, 0.8, 1.28), ZH, 65), control=True, cscale=0.5),
    S("s08", 20.8, 21.7, "PP Mercurio, riflesso sulle lenti: «Sentiamo.»",
      f"close-up of {CHAR['mercurio']} saying one word, the room reflected in his mirrored lenses",
      refs=("mercurio",), cam=C((2.9, 0.2, 1.24), MH, 100), control=True, cscale=0.5),
    S("s09", 21.7, 24.4, "Zeffiro sorride, «Il Cavaliere Solitario…», fumo",
      f"close-up of {CHAR['zeffiro']} grinning with self-satisfaction, smoke rising from his cigarette",
      refs=("zeffiro",), cam=C((2.9, 0.8, 1.22), ZH, 75), control=True, cscale=0.5),
    S("s10", 24.4, 27.5, "Quinta di spalle su Zeffiro, Mercurio ascolta, Sandro sullo sfondo",
      f"over-the-shoulder shot from behind {CHAR['zeffiro']}, facing {CHAR['mercurio']} who listens at the table, "
      f"far in the background behind the counter {CHAR['sandro']}; {SET}", refs=("zeffiro", "mercurio", "sandro"),
      cam=C((4.2, -1.0, 1.3), (-0.5, 1.2, 1.2), 28)),
    S("s11", 27.5, 31.0, "MPP Sandro che asciuga un bicchiere: il compare. Push-in lento.",
      f"medium close-up of {CHAR['sandro']} behind the bar counter drying a glass with a white cloth, "
      "unnoticed, mirrors and bottles behind him, slow push-in", refs=("sandro",),
      cam=C((-2.6, 1.0, 1.6), SH, 60, loc1=(-3.0, 1.0, 1.62)), control=True, cscale=0.5),
    S("s12", 31.0, 32.5, "PP Zeffiro che sorride con la sigaretta",
      f"close-up of {CHAR['zeffiro']} smiling with a cigarette in his lips", refs=("zeffiro",),
      cam=C((3.5, 0.75, 1.24), ZH, 85), control=True, cscale=0.5),
    S("s13", 32.5, 36.0, "Il vetro della porta si infrange, Flora sulla soglia in controluce",
      f"the glass entrance door of the café shatters inward in slow motion, {CHAR['flora']} stands in the doorway "
      "backlit by the sun, dress and hair blown by the wind, sun flare, papers and rose petals flying, dolly-in",
      refs=("flora",), cam=C((1.2, 0.5, 1.4), (1.5, -3.5, 1.5), 35, loc1=(1.35, -0.6, 1.45))),
    S("s14", 36.0, 37.5, "PPP Mercurio si abbassa gli occhiali con un dito",
      f"extreme close-up of {CHAR['mercurio']} lowering his sunglasses with one finger, eyes revealed",
      refs=("mercurio",), cam=C((3.05, 0.2, 1.22), MH, 135), control=True, cscale=0.5),
    S("s15", 37.5, 38.8, "PPP Zeffiro occhi sgranati, la sigaretta scivola dalle labbra",
      f"extreme close-up of {CHAR['zeffiro']} eyes wide open in shock, the cigarette slipping from his lips",
      refs=("zeffiro",), cam=C((3.35, 0.8, 1.22), ZH, 135), control=True, cscale=0.5),
    S("s16", 38.8, 41.0, "Ralenti: la sigaretta cade tra le schegge di vetro, scintille",
      "slow motion macro shot of a lit cigarette falling onto a tiled floor among shards of broken glass, "
      "bouncing and rolling, tiny sparks", cam=C((3.0, -0.6, 0.25), (3.1, -0.4, 0.0), 50), control=False),
    S("s17", 41.0, 43.0, "Flora percorre il bancone verso gli sgabelli, Sandro la osserva",
      f"{CHAR['flora']} walks gracefully along the bar counter towards the red stools, {CHAR['sandro']} watches "
      f"her from behind the counter; {SET}", refs=("flora", "sandro"),
      cam=C((-1.2, -2.8, 1.5), (-3.2, 0.5, 1.3), 32)),
    S("s18", 43.0, 44.6, "Dettaglio: Flora siede e apre la conchiglia, le perle brillano",
      "close-up of a woman's hands with red nails opening a mother-of-pearl seashell on a bar counter, "
      "full of shining pearls, cream floral sleeve", refs=("flora",),
      cam=C((-2.6, 2.1, 1.35), (-3.1, 2.5, 1.05), 50), control=False),
    S("s19", 44.6, 47.3, "Campo lungo: Flora al bancone, i due al tavolo, Sandro dietro il bancone",
      f"wide shot {SET}; {CHAR['flora']} sits on the last red stool at the counter, the two men sit at the "
      f"table by the window, {CHAR['sandro']} behind the counter", refs=("flora", "zeffiro", "mercurio", "sandro"),
      cam=C((4.6, -3.0, 2.3), (-1.0, 1.5, 1.0), 24)),
    S("s20", 47.3, 52.5, "Due-figure al tavolo, sguardi, fumo, push-in",
      f"two-shot in profile of {CHAR['zeffiro']} and {CHAR['mercurio']} sitting face to face at a café table, "
      "tense glances, cigarette smoke, slow push-in", refs=("zeffiro", "mercurio"),
      cam=C((4.6, 0.5, 1.5), (3.1, 0.5, 1.0), 35, loc1=(4.2, 0.5, 1.45))),
    S("s21", 52.5, 56.0, "Dettaglio: Sandro estrae la doppietta da sotto il bancone",
      f"close shot behind a bar counter, the hands of {CHAR['sandro']} pulling a double-barreled shotgun out from "
      "under the counter, shallow depth of field", refs=("sandro",),
      cam=C((-4.75, -0.6, 1.3), (-4.4, 1.0, 0.9), 40), control=False),
    S("s22", 56.0, 60.0, "Mercurio e Zeffiro, seduti, puntano le pistole",
      f"{CHAR['zeffiro']} and {CHAR['mercurio']} remain seated at the table and raise their revolvers, "
      "aiming towards the bar counter", refs=("zeffiro", "mercurio"),
      cam=C((4.5, 0.5, 1.2), (2.5, 0.5, 1.1), 30)),
    S("s23", 60.0, 62.5, "Plongée sul triangolo di armi con Flora in mezzo",
      f"high angle shot from above of a Mexican standoff {SET}: two seated men at a table aim revolvers, the "
      "barman aims a shotgun, the red-haired woman on a stool in the middle, rose petals on the floor",
      refs=("flora", "zeffiro", "mercurio", "sandro"), cam=C((0.0, -2.9, 3.05), (-0.3, 1.0, 0.5), 16)),
    S("s24", 62.5, 65.0, "Zenitale sul tavolo, canne puntate, petali, rotazione lenta 3°",
      "top-down overhead shot of a café table with espresso cups, two arms aiming revolvers outward, rose petals "
      "on the floor, very slow rotation", cam=C((3.2, 0.5, 3.0), (3.2, 0.5, 0.0), 35, roll0=0, roll1=3)),
    S("s25", 65.0, 66.5, "PPP Zeffiro: sudore, battito di ciglia",
      f"extreme close-up of {CHAR['zeffiro']}, a drop of sweat on his forehead, he blinks, tense",
      refs=("zeffiro",), cam=C((3.3, 0.85, 1.22), ZH, 135), control=True, cscale=0.5),
    S("s26", 66.5, 68.0, "PPP Mercurio: nelle lenti si riflette la sala, luce rossa",
      f"extreme close-up of {CHAR['mercurio']}, the room and a red light reflected in his mirrored lenses",
      refs=("mercurio",), cam=C((3.1, 0.15, 1.22), MH, 135), control=True, cscale=0.5),
    S("s27", 68.0, 69.2, "PPP Sandro che prende la mira, baffi",
      f"extreme close-up of {CHAR['sandro']} aiming down a shotgun, one eye squinting, big moustache",
      refs=("sandro",), cam=C((-3.6, 0.7, 1.65), SH, 100), control=False),
    S("s28", 69.2, 70.0, "Flora soffia sulla conchiglia",
      f"close-up of {CHAR['flora']} gently blowing over an open mother-of-pearl seashell, calm smile",
      refs=("flora",), cam=C((-2.55, 2.3, 1.52), FH, 85), control=True, cscale=0.5),
    S("r25", 70.0, 70.6, "Terzo giro: Zeffiro", "", kind="reuse", src=("s25", 0.6)),
    S("r26", 70.6, 71.2, "Terzo giro: Mercurio", "", kind="reuse", src=("s26", 0.6)),
    S("r27", 71.2, 71.8, "Terzo giro: Sandro", "", kind="reuse", src=("s27", 0.4)),
    S("s30", 71.8, 72.6, "Dettaglio: dito sul grilletto del revolver, il cane si arma",
      "macro close-up of a finger tightening on the trigger of a revolver, the hammer cocking back, powder-blue "
      "suit sleeve", cam=C((2.55, -0.65, 1.12), (2.85, -0.05, 1.05), 70), control=False),
    S("flash", 72.6, 72.7, "Fotogramma bianco di flash", "", kind="flash"),
    S("s32", 72.7, 73.6, "Dito di Sandro sul grilletto, il cane che si alza",
      "macro close-up of an old man's finger on the trigger of a double-barreled shotgun, the hammer rising, "
      "white rolled-up shirt sleeve", cam=C((-3.7, 0.15, 1.5), (-3.97, 0.66, 1.39), 70), control=False),
    S("s33", 73.6, 74.8, "Ralenti: petali rossi sul pavimento, cade una goccia",
      "slow motion macro of red rose petals on sea-foam green floor tiles, a single drop of liquid falls and "
      "splashes", cam=C((0.0, 0.0, 0.15), (0.3, 0.3, 0.0), 50), control=False),
    S("s34", 74.8, 77.0, "PP Flora con la conchiglia: «Tre.»",
      f"close-up of {CHAR['flora']} holding an open seashell full of pearls, she says one word with a sly smile",
      refs=("flora",), cam=C((-2.5, 2.2, 1.52), FH, 85), control=True, cscale=0.5),
    S("s35", 77.0, 80.0, "Tutte le armi sparano: esplode una nuvola di petali di rosa al ralenti",
      f"wide shot {SET}: all the guns fire at once but shoot clouds of red rose petals instead of bullets, a "
      "huge explosion of rose petals in slow motion, muzzle flashes, smoke from the barrels, camera shake",
      refs=("flora", "zeffiro", "mercurio", "sandro"),
      cam=C((4.6, -3.0, 2.0), (-1.0, 1.4, 1.1), 24, loc1=(4.3, -2.7, 1.95))),
    S("s36", 80.0, 81.8, "Zeffiro e Mercurio coperti di petali, impietriti",
      f"two-shot of {CHAR['zeffiro']} and {CHAR['mercurio']} frozen in shock at the table, covered in red rose "
      "petals, smoke from their revolver barrels", refs=("zeffiro", "mercurio"),
      cam=C((4.4, 0.5, 1.4), (3.1, 0.5, 1.0), 35)),
    S("s37", 81.8, 83.0, "PP Flora sorride fra i petali in caduta",
      f"close-up of {CHAR['flora']} smiling as red rose petals fall slowly around her", refs=("flora",),
      cam=C((-2.55, 2.75, 1.52), FH, 75), control=True, cscale=0.5),
    S("black1", 83.0, 86.0, "Stacco a nero nel silenzio", "", kind="black"),
    S("s39", 86.0, 91.0, "Dettaglio: la mano di Sandro lascia cadere le perle in un bicchiere, accanto la doppietta",
      "close-up on a bar counter: an old man's hand lets shining pearls fall one by one into an empty glass, "
      "a double-barreled shotgun lies beside it, rose petals on the counter", refs=("sandro",),
      cam=C((-3.4, 1.8, 1.45), (-4.0, 1.3, 1.18), 60), control=False),
    S("s40", 91.0, 95.0, "Sandro e Flora complici al bancone; lui piega il panno: «Il caffè lo offre la casa.»",
      f"{CHAR['sandro']} and {CHAR['flora']} at the bar counter sharing a complicit look, he folds his white "
      f"cloth; rose petals everywhere; {SET}", refs=("sandro", "flora"),
      cam=C((-2.2, 1.3, 1.55), (-4.0, 1.9, 1.45), 32)),
    S("s40b", 95.0, 98.5, "Flora intasca le perle",
      f"close shot of {CHAR['flora']} slipping the pearls into her dress pocket and closing the seashell",
      refs=("flora",), cam=C((-2.6, 2.9, 1.3), (-3.15, 2.5, 1.05), 50), control=True, cscale=0.5),
    S("s41", 98.5, 104.0, "Flora esce dalla porta rotta in controluce nel tramonto; i due di spalle al tavolo",
      f"wide shot {SET}: {CHAR['flora']} walks out through the broken glass door into the sunset light, rose "
      "petals floating in the air, two men seen from behind remain seated at the table",
      refs=("flora",), cam=C((4.6, 2.6, 1.6), (1.5, -3.5, 1.2), 28)),
    S("s42", 104.0, 105.3, "Esterno: Alfa Spider rossa che parte sul Lungarno, Ponte Vecchio al tramonto",
      "wide shot of a red 1970s Italian convertible roadster pulling away along the riverside road in Florence at "
      "sunset, the old medieval bridge lined with little houses over the river, golden reflections on the water",
      refs=("flora",), cam=C((-8.0, 98.5, 1.5), (2.0, 101.5, 0.6), 35)),
    S("s43", 105.3, 110.0, "Nel bar pieno di petali, i due imbambolati capiscono. Push-in: «Il compare.»",
      f"wide shot of {CHAR['zeffiro']} and {CHAR['mercurio']} sitting dazed at the table in a café covered in "
      "red rose petals, slowly realizing, slow push-in", refs=("zeffiro", "mercurio"),
      cam=C((0.5, -2.2, 1.5), (3.2, 0.5, 1.0), 30, loc1=(1.4, -1.4, 1.4))),
    S("s44", 110.0, 115.0, "Esterno: la Spider corre sul Lungarno, pan lento a destra sul Ponte Vecchio",
      "the red convertible roadster drives along the Arno riverside at sunset, slow pan right to the old bridge "
      "lined with houses, sparkling reflections on the river",
      cam=C((5.0, 98.0, 2.0), (12.0, 101.5, 0.8), 35, target1=(40.0, 120.0, 5.0))),
    S("s45", 115.0, 118.2, "PP Flora in decappottabile: occhialoni, capelli al vento, ride. Fermo immagine.",
      f"close-up of {CHAR['flora']} driving a red convertible, huge 1970s sunglasses, hair blowing in the wind, "
      "sunset light, she smiles then bursts out laughing", refs=("flora",),
      cam=C((0, 0, 0), (0, 0, 0), 50), control=True, cscale=0.5),
    S("black2", 118.2, 118.8, "Nero. Fine.", "", kind="black"),
]


def frames_needed(shot):
    n = max(17, round((shot["t1"] - shot["t0"]) * FPS) + 1)
    return min(81, ((n - 1 + 3) // 4) * 4 + 1)   # 4k+1, tra 17 e 81


def check():
    t = 0.0
    for s in SHOTS:
        assert abs(s["t0"] - t) < 1e-6, (s["id"], s["t0"], t)
        assert s["t1"] > s["t0"]
        t = s["t1"]
    assert abs(t - DURATION) < 1e-6, t
    return True


if __name__ == "__main__":
    import json
    check()
    gen = [s for s in SHOTS if s["kind"] == "gen"]
    print(f"{len(SHOTS)} segmenti, {len(gen)} clip da generare, "
          f"{sum(s['control'] for s in gen)} guidate dalla profondità Blender")
    print("frame totali da generare:", sum(frames_needed(s) for s in gen))
    json.dump(dict(fps=FPS, duration=DURATION, style=STYLE, negative=NEGATIVE, chars=CHAR, refs=REFS,
                   lines=LINES, shots=SHOTS), open("shots.json", "w"), indent=1, ensure_ascii=False)
