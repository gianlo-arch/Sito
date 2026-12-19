"""Piano Wan 2.2 I2V per «Primavera di piombo».

Ogni shot del montaggio rivisto su Higgsfield diventa una clip Wan 2.2 A14B Image→Video
che parte dal fotogramma reale d'inizio shot. Gli shot oltre 5 s sono divisi in parti.
Titoli e neri restano quelli del montaggio ("orig").
"""
import json, math, sys

S = "1970s Italian crime film, Florence 1975, shot on 35mm anamorphic film, warm golden backlight, film grain, cinematic, photorealistic"
# (inizio, fine, prompt | "orig")
SHOTS = [
    (0.0, 3.417, "close-up of a vintage jukebox, a man's hand presses a selection button, the vinyl record starts spinning, slow push-in"),
    (3.417, 7.625, "orig"),
    (7.625, 16.792, "the camera slowly pulls back from the glowing jukebox revealing a sunlit 1970s Florentine bar with green tiles and floral wallpaper; two men sit at a small table by the window: a curly-haired man in a light blue suit gesturing with a cigarette while talking, and a man in a red leather jacket and aviator sunglasses listening; a moustached barman dries a glass behind the counter"),
    (16.792, 20.417, "close-up of the curly-haired man in a light blue suit with a wide white collar, sitting by the sunlit window blinds, he talks with a sly grin, holding a cigarette"),
    (20.417, 21.792, "close-up of a man with a moustache, aviator sunglasses and red leather jacket, deadpan, he says one word and slightly nods"),
    (21.792, 27.5, "close-up of the curly-haired man in a light blue suit smoking a cigarette, he exhales smoke into the golden backlight and talks animatedly with a sardonic smile"),
    (27.5, 31.792, "rack focus to an old moustached barman in a black waistcoat and white shirt behind the bar counter, slowly drying a glass with a white towel, bottles behind him"),
    (31.792, 36.625, "a beautiful red-haired woman in a long flowing floral dress walks in through the bar's glass door, strongly backlit by golden sunlight, slow motion, the dress and long hair float"),
    (36.625, 38.5, "extreme close-up of a man lowering his aviator sunglasses with one finger, staring intensely"),
    (38.5, 39.167, "extreme close-up of the curly-haired man staring wide-eyed in amazement, a cigarette hanging from his lips"),
    (39.167, 41.0, "a lit cigarette falls in slow motion onto the patterned tile floor"),
    (41.0, 43.833, "the red-haired woman in a floral dress walks to the bar counter and places a seashell-shaped powder compact on it, the old barman watches her"),
    (43.833, 45.625, "the red-haired woman opens a seashell powder compact and powders her cheek with a puff, calm and elegant"),
    (45.625, 48.708, "wide shot of the bar: the red-haired woman sits at the counter powdering her face and speaking, the two men at the table by the jukebox look at her, the barman behind the counter"),
    (48.708, 53.375, "two-shot of the curly-haired man in blue and the man in red leather and aviators at the table, tension rises, the man in red slowly raises a revolver and points it at the other's temple"),
    (53.375, 55.583, "close-up of the old moustached barman with glasses behind bottles on the counter, a sly knowing look"),
    (55.583, 58.875, "the two men at the table point revolvers at each other across the table, Mexican standoff, the curly-haired man speaks with a crooked smile"),
    (58.875, 62.292, "top-down zenith shot of the bar: the barman aims a double-barrel shotgun over the counter, the two men at the round table aim revolvers at each other, the woman at the counter, sunlight stripes on the floor"),
    (62.292, 63.5, "extreme close-up of a man's eyes, sweat on his forehead, tense"),
    (63.5, 64.708, "extreme close-up of aviator sunglasses reflecting the bar, tense standoff"),
    (64.708, 65.917, "extreme close-up of the old barman with glasses peering over the barrels of a shotgun"),
    (65.917, 67.458, "close-up of the red-haired woman with a seashell compact, a revolver pointed in the blurred background, she counts softly"),
    (67.458, 68.25, "extreme close-up of a man's eyes, sweat, a twitch"),
    (68.25, 68.958, "extreme close-up of aviator sunglasses reflecting the bar"),
    (68.958, 69.833, "extreme close-up of the old barman peering over the shotgun barrels"),
    (69.833, 71.167, "close-up of the red-haired woman with a seashell compact, a revolver pointed in the blurred background, she counts softly"),
    (71.167, 71.667, "extreme close-up of a finger squeezing the trigger of a revolver"),
    (71.667, 72.542, "close-up of a revolver held by a hand in red leather, the hammer falls, muzzle flash"),
    (72.542, 74.208, "a drop falls in slow motion onto red rose petals on the tiled floor, shallow depth of field"),
    (74.208, 75.75, "close-up of the red-haired woman with flowers in her hair, she smiles and says one word, holding a seashell compact"),
    (75.75, 80.458, "wide shot of the bar: the barman, and the two men fire their guns at the same time, but instead of bullets the guns burst into huge clouds of pink rose petals that fill the air, the woman sits calmly at the counter, slow motion"),
    (80.458, 83.792, "the two men at the table, stunned, holding smoking revolvers, rose petals raining down on them and in their hair, slow motion"),
    (83.792, 85.25, "close-up of the red-haired woman smiling serenely as rose petals float around her"),
    (85.25, 85.667, "orig"),
    (85.667, 89.542, "close-up on the bar counter: the barman's hand drops brass bullets one by one into an empty shot glass next to a shotgun and an ashtray"),
    (89.542, 93.792, "the old barman folds a white cloth on the counter and talks kindly to the red-haired woman who leans on the counter smiling, rose petals everywhere"),
    (93.792, 98.917, "from behind, the two men sit at the table covered in rose petals, while the red-haired woman walks out of the bar door into the bright golden sunlight"),
    (98.917, 104.917, "a red 1960s Alfa Romeo Spider convertible on the Lungarno in Florence at sunset, Ponte Vecchio in the background, rose petals in the wind, the car drives toward the camera"),
    (104.917, 109.958, "wide shot of the bar: the two men sit side by side at the small table covered with rose petals, deflated, they each say a few words, golden light"),
    (109.958, 118.25, "close-up of the red-haired woman driving a convertible, wind blowing her long hair, she puts on big 1970s tinted sunglasses and smiles, Florence river blurred behind"),
    (118.25, 118.833, "orig"),
]

# fotogramma di partenza diverso dall'inizio del segmento (lo zoom dal jukebox inventava personaggi)
FRAME_AT = {"w02a": 9.03}
PROMPT = {
    "w02a": "slow gentle dolly-in on a sunlit 1970s Florentine bar: a curly-haired man in a light blue suit gestures with a cigarette while talking to a man in a red leather jacket and aviator sunglasses at a small table by the window, glowing jukebox behind them, the same two men throughout",
    "w32a": "close-up of the red-haired woman with flowers in her hair, she lowers the seashell compact, looks up and smiles serenely while pink rose petals float slowly around her in the golden light",
    "w36b": "from behind two seated men covered in rose petals, the red-haired woman in a long floral dress walks out through the open bar door into the bright golden sunlight and disappears, the men do not move, static camera",
}


def segmenti(maxd=5.0):
    out = []
    for n, (a, b, p) in enumerate(SHOTS):
        d = b - a
        k = 1 if p == "orig" else math.ceil(d / maxd - 1e-6)
        for j in range(k):
            s, e = a + d * j / k, a + d * (j + 1) / k
            fr = max(33, min(81, 4 * math.ceil((e - s) * 16 / 4) + 1))
            out.append(dict(id=f"w{n:02d}{'abc'[j]}", start=round(s, 3), dur=round(e - s, 3), frames=fr,
                            orig=p == "orig", prompt=None if p == "orig" else f"{p}. {S}"))
            sid = out[-1]["id"]
            if sid in PROMPT:
                out[-1]["prompt"] = f"{PROMPT[sid]}. {S}"
            if sid in FRAME_AT:
                out[-1]["frame_at"] = FRAME_AT[sid]
    return out

if __name__ == "__main__":
    seg = segmenti()
    json.dump(seg, open(sys.argv[1] if len(sys.argv) > 1 else "piano.json", "w"), indent=1, ensure_ascii=False)
    g = [s for s in seg if not s["orig"]]
    print(len(seg), "segmenti,", len(g), "da generare,", sum(s["frames"] for s in g), "fotogrammi")
