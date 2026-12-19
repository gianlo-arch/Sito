"""«Primavera di piombo» — nuovo film Wan 2.2 dai fotogrammi e dalla musica del montaggio Higgsfield.

Non è una copia shot per shot: inquadrature nuove (orbite, gru, carrelli, ralenti, macro),
tagli agganciati agli attacchi della colonna sonora (152 BPM, Regia /api/beats), cartelli gialli
dei personaggi. Ogni clip parte da un fotogramma del film (secondi) o da uno still Higgsfield
(file in img/). Le battute delle voci cadono sugli stessi momenti della storia.
Uso: python nuovo.py [nuovo.json]
"""
import json, math, sys

S = ("1970s Italian crime film, Florence 1975, shot on 35mm anamorphic film, warm golden backlight, "
     "film grain, cinematic, photorealistic, consistent faces")
# (inizio, fine, sorgente, prompt) — sorgente: secondi nel montaggio, "img/NN.png" o "orig"
SHOTS = [
    (0.0, 3.417, 1.5, "extreme close-up macro of the needle dropping on a spinning red vinyl record inside a vintage jukebox, the camera slowly orbits around the turntable, warm neon reflections"),
    (3.417, 7.625, "orig", None),  # titolo originale
    (7.625, 11.87, 103.0, "slow crane shot rising up over the Lungarno at sunset, the red convertible parked by the lamp post, Ponte Vecchio and the Florence skyline glowing in the haze, rose petals drifting in the air"),
    (11.87, 16.77, 12.5, "slow lateral tracking shot gliding along the window of a sunlit 1970s Florentine bar, past the glowing jukebox, toward two men talking at a small table, golden dust in the light beams"),
    (16.77, 21.01, 18.0, "the camera slowly orbits around a curly-haired man in a light blue suit with a wide collar sitting by the window blinds, he talks with a sly grin and gestures with his hand"),
    (21.01, 24.17, 20.8, "slow push-in on a man with a moustache, aviator sunglasses and a red leather jacket, deadpan, he says one word and slightly tilts his head, smoke drifting across the frame"),
    (24.17, 28.0, 23.0, "low angle close-up, the curly-haired man in a light blue suit laughs and talks animatedly, he leans back in the golden backlight, the camera tilts down slowly"),
    (28.0, 31.95, 29.5, "low angle shot, an old moustached barman with glasses lifts a wine glass to the light and inspects it, then polishes it with a white towel, the camera slowly cranes up, bottles glowing behind him"),
    (31.95, 36.6, 33.5, "a red-haired woman in a long flowing floral dress walks in through the bar door, the camera dollies backward in front of her, slow motion, strong golden backlight, rose petals swirling around her"),
    (36.6, 40.36, "img/59.png", "fashion portrait of a red-haired woman with flowers in her hair, a soft wind blows her long hair, pink rose petals fly past the camera, she lifts her chin and gives a confident half smile, slow push-in"),
    (40.36, 43.89, 37.0, "extreme close-up, a man slowly lowers his aviator sunglasses with one finger and stares, the camera pushes in on his eyes"),
    (43.89, 45.4, 38.8, "extreme close-up of a curly-haired man staring wide-eyed, his jaw drops and the cigarette falls from his lips in slow motion"),
    (45.4, 48.34, 42.0, "the red-haired woman in a floral dress reaches the bar counter and talks softly, the camera arcs slowly around her, the old barman watches from behind the counter"),
    (48.34, 51.62, 44.5, "close-up of the red-haired woman opening a seashell powder compact and speaking softly, slow rack focus from her hands to her face, golden window light"),
    (51.62, 54.71, "img/55.png", "slow dolly-in across the sunlit bar: the woman powders her cheek at the counter while the two men at the table by the jukebox stare at her, the barman watches"),
    (54.71, 57.47, 54.0, "close-up of the old barman with glasses, he slowly reaches under the counter and lifts a double-barrel shotgun into frame, the camera tilts up with it"),
    (57.47, 61.35, 57.0, "two men across a small table point revolvers at each other, the curly-haired man talks with a crooked smile, slow low-angle orbit around the table, light beams through the blinds"),
    (61.35, 63.04, "img/58.png", "fast push-in on a frozen Mexican standoff in the sunlit bar: the barman aims a shotgun, the two men aim revolvers, the woman sits calmly at the counter"),
    (63.04, 64.67, "img/54.png", "top-down overhead shot slowly rotating above the standoff in the bar, stripes of sunlight on the floor, nobody moves"),
    (64.67, 67.5, 66.5, "close-up of the red-haired woman holding a seashell compact, she counts softly, a revolver pointed in the blurred background, slow push-in"),
    (67.5, 68.29, 62.8, "extreme close-up of a man's eyes, a drop of sweat runs down his forehead"),
    (68.29, 68.99, 64.0, "extreme close-up of aviator sunglasses reflecting the bar, the camera creeps closer"),
    (68.99, 71.52, 70.5, "close-up of the red-haired woman with a seashell compact, she says one word, a revolver pointed in the blurred background, the camera slowly circles"),
    (71.52, 72.28, 71.3, "extreme close-up of a finger slowly squeezing the trigger of a revolver"),
    (72.28, 74.09, 73.0, "macro shot, a single drop falls in slow motion onto red rose petals on the marble floor and splashes, shallow depth of field"),
    (74.09, 75.77, 74.8, "close-up of the red-haired woman with flowers in her hair, she smiles and says one word, golden light"),
    (75.77, 80.5, 76.0, "slow motion bullet-time: the camera orbits half way around the bar as the barman and the two men fire their guns and instead of bullets huge clouds of pink rose petals burst out and fill the air, the woman sits calmly at the counter"),
    (80.5, 84.22, 81.0, "the two stunned men at the table holding revolvers, pink rose petals raining down on them and stuck in their hair, the camera cranes slowly up and back, slow motion"),
    (84.22, 85.25, 84.0, "close-up of the red-haired woman looking down at her compact and smiling serenely as rose petals float around her"),
    (85.25, 85.667, "orig", None),
    (85.667, 89.51, 87.5, "macro close-up on the bar counter, the barman's hand opens and drops brass bullets one by one into an empty shot glass, they bounce and clink, slow motion, slow dolly across"),
    (89.51, 94.44, "img/56.png", "the cheerful old barman ties his apron and talks kindly to the red-haired woman leaning on the counter, she smiles, rose petals drifting, slow arc around them"),
    (94.44, 99.17, 95.0, "from behind two seated men covered in rose petals, the red-haired woman in a floral dress walks out through the bright open door into the golden sunlight and disappears, slow push-in between the men"),
    (99.17, 103.17, 100.0, "tracking shot moving alongside a red 1960s convertible on the Lungarno at sunset, rose petals blowing in the wind, Ponte Vecchio in the background"),
    (103.17, 106.37, "img/57.png", "slow dolly-in on two deflated men sitting side by side at a small table, covered in rose petals, the curly-haired man mutters a word, golden light"),
    (106.37, 109.34, 108.0, "wide shot of the bar, the man in the red leather jacket and aviators answers with one word and both men lift their espresso cups, the camera slowly pulls back"),
    (109.34, 113.62, 111.0, "close-up of the red-haired woman driving a convertible, wind blowing her long hair, she slides on big 1970s tinted sunglasses and smiles, the camera tracks with the car"),
    (113.62, 118.25, 100.0, "the red convertible drives away along the Lungarno into the sunset, the camera cranes up high, rose petals swirling, Ponte Vecchio glowing"),
    (118.25, 118.833, "orig", None),
]

# cartelli gialli (Anton) e didascalia di luogo
CARTELLI = [
    dict(text="Firenze, 1975.", start=8.2, end=11.6, x=108, y=688, size=44, font="SpecialElite", shadow=True),
    dict(text="ZEFFIRO", start=17.3, end=20.6, x=110, y=620, size=120, font="Anton", color="0xF5C518", shadow=True),
    dict(text="MERCURIO", start=21.3, end=23.9, x=110, y=620, size=120, font="Anton", color="0xF5C518", shadow=True),
    dict(text="SANDRO", start=28.4, end=31.6, x="w-text_w-110", y=620, size=120, font="Anton", color="0xF5C518", shadow=True),
    dict(text="FLORA", start=37.0, end=40.1, x="w-text_w-110", y=620, size=140, font="Anton", color="0xF5C518", shadow=True),
    dict(text="FINE", start=114.9, end=118.25, x="(w-text_w)/2", y="(h-text_h)/2", size=180, font="Anton", color="0xF5C518", shadow=True),
]


def segmenti():
    out = []
    for n, (a, b, src, p) in enumerate(SHOTS):
        d = b - a
        assert d <= 5.06, (n, d)
        fr = max(33, min(81, 4 * math.ceil(d * 16 / 4) + 1))
        out.append(dict(id=f"n{n:02d}", start=round(a, 3), dur=round(d, 3), frames=fr, orig=src == "orig",
                        src=src, prompt=None if src == "orig" else f"{p}. {S}"))
    return out


if __name__ == "__main__":
    seg = segmenti()
    json.dump(dict(segmenti=seg, cartelli=CARTELLI), open(sys.argv[1] if len(sys.argv) > 1 else "nuovo.json", "w"),
              indent=1, ensure_ascii=False)
    g = [s for s in seg if not s["orig"]]
    print(len(seg), "segmenti,", len(g), "da generare,", sum(s["frames"] for s in g), "fotogrammi,",
          round(sum(s["dur"] for s in seg), 3), "s")
