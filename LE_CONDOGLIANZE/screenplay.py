"""
LE CONDOGLIANZE - screenplay (dialogue supplied by the author, used in full).

t     = start of speech in seconds on the film timeline
space = acoustic space / microphone perspective used by the mixer
"""

LINES = [
 # --- SCENA I - Il contratto ------------------------------------------------
 dict(id="B01", who="BIANCA",  t=4.15,   it="Quanto vuole per piangere?",
      en="How much do you charge to weep?", space="car", pace=1.00),
 dict(id="L01", who="LIDIA",   t=10.0,  it="Dipende.",
      en="That depends.", space="car", pace=1.05),
 dict(id="B02", who="BIANCA",  t=11.35,  it="Da cosa?",
      en="On what?", space="car", pace=1.05),
 dict(id="L02", who="LIDIA",   t=12.62,  it="Da quanto gli volevo bene.",
      en="On how much I loved him.", space="car", pace=1.02),
 dict(id="B03", who="BIANCA",  t=17.0,  it="Moltissimo.",
      en="Very much.", space="car_far", pace=1.05),
 dict(id="L03", who="LIDIA",   t=19.2,  it="Allora trentamila.",
      en="Then thirty thousand.", space="car_far", pace=1.02),
 dict(id="B04", who="BIANCA",  t=22.4,  it="Gliene do cinquanta se sviene.",
      en="I'll give you fifty if you faint.", space="car", pace=0.98),
 # --- SCENA II - Le istruzioni ----------------------------------------------
 dict(id="B05", who="BIANCA",  t=29.35,  it="Si chiamava Vittorio.",
      en="His name was Vittorio.", space="bag", pace=1.02),
 dict(id="L04", who="LIDIA",   t=31.2,  it="Lo so. C'è scritto fuori.",
      en="I know. It says so outside.", space="car", pace=1.02),
 dict(id="B06", who="BIANCA",  t=33.25,  it="Quando arriva la bara, lei gli corre incontro.",
      en="When the coffin arrives, you run to meet him.", space="car", pace=0.98),
 dict(id="B07", who="BIANCA",  t=36.78,  it="Lo chiama amore mio. Gli dice che non può lasciarla.",
      en="You call him my love. You tell him he cannot leave you.", space="car", pace=0.98),
 dict(id="L05", who="LIDIA",   t=40.7,  it="E poi?",
      en="And then?", space="car", pace=1.05),
 dict(id="B08", who="BIANCA",  t=41.62,  it="Poi guardo le altre.",
      en="Then I watch the other women.", space="car", pace=1.05),
 dict(id="L06", who="LIDIA",   t=43.75,  it="Aah.",
      en="Ah.", space="car", pace=1.75),
 dict(id="L07", who="LIDIA",   t=44.75,  it="E se non c'è?",
      en="And if she isn't here?", space="car", pace=1.02),
 dict(id="B09", who="BIANCA",  t=47.10,  it="Non sarebbe mai mancata.",
      en="She would never have missed it.", space="car", pace=1.00),
 # --- SCENA III - La rappresentazione ---------------------------------------
 dict(id="L08", who="LIDIA",   t=56.55,  it="Vittorio!",
      en="Vittorio!", space="far", pace=1.15, shout=True),
 dict(id="L09", who="LIDIA",   t=58.40,  it="Amore mio!",
      en="My love!", space="far", pace=1.10, shout=True),
 dict(id="L10", who="LIDIA",   t=61.35,  it="Me l'avevi promesso! Me l'avevi promesso!",
      en="You promised me! You promised me!", space="far", pace=1.05, shout=True),
 # --- SCENA V - Le condoglianze ---------------------------------------------
 dict(id="B10", who="BIANCA",  t=100.20, it="Da quanto?",
      en="How long?", space="wall", pace=1.10),
 dict(id="A01", who="ALBERTO", t=102.30, it="Ventisei anni.",
      en="Twenty-six years.", space="wall", pace=1.12),
 dict(id="B11", who="BIANCA",  t=105.00, it="Io ventitré.",
      en="Twenty-three, for me.", space="wall", pace=1.12),
 dict(id="B12", who="BIANCA",  t=109.30, it="Allora le condoglianze gliele devo fare io.",
      en="Then it is I who owe you condolences.", space="wall", pace=1.02),
 # --- SCENA VI - Epilogo ----------------------------------------------------
 dict(id="L11", who="LIDIA",   t=117.75, it="Signora?",
      en="Signora?", space="ground", pace=1.05),
]

# --- The second cut: the trap is spoken aloud, and the film gets its ending. Times are those of the set-ups in timeline.EXTRA -----------------
LINES2 = [
 dict(id="N01", who="BIANCA", t=33.48, it="L'ha tagliata lui.", en="He's the one who cut it.", space="car", pace=1.04),
 dict(id="N02", who="LIDIA",  t=35.08, it="E la mano?", en="And the hand?", space="car", pace=1.02),
 dict(id="N03", who="BIANCA", t=36.02, it="È per quella che pago.", en="That is what I'm paying for.", space="car", pace=1.04),
 dict(id="N04", who="LIDIA",  t=132.30, it="Tua moglie paga meglio di te.", en="Your wife pays better than you did.", space="close", pace=1.06),
 dict(id="N05", who="LIDIA",  t=141.10, it="L'ha trovata, l'amante?", en="Did you find her? The lover?", space="car", pace=1.04),
 dict(id="N06", who="BIANCA", t=143.70, it="Sì.", en="Yes.", space="car", pace=1.15),
 dict(id="N07", who="BIANCA", t=145.50, it="Ero io.", en="It was me.", space="car", pace=1.15),
 dict(id="N08", who="LIDIA",  t=156.40, it="Quanto le devo?", en="How much do I owe you?", space="car", pace=1.12),
]

# --- The third cut: the bait hurts the right person. A* and B* marked `same` are the lines of the first cut, spoken in a new set-up. ------------
LINES3 = [
 dict(id="M01", who="LIDIA",   t=34.98, it="E qui chi c'era?", en="And who was here?", space="car", pace=1.02),
 dict(id="M02", who="BIANCA",  t=36.35, it="La pago per saperlo.", en="That's what I'm paying you to find out.", space="car", pace=1.04),
 dict(id="A11", same="A01", who="ALBERTO", t=225.70, it="Ventisei anni.", en="Twenty-six years.", space="wall", pace=1.),
 dict(id="B21", same="B11", who="BIANCA",  t=228.10, it="Io ventitré.", en="Twenty-three, for me.", space="wall", pace=1.),
 dict(id="M03", who="ALBERTO", t=230.35, it="E la ragazza?", en="And the girl?", space="wall", pace=1.12),
 dict(id="M04", who="BIANCA",  t=237.55, it="Cinquantamila lire.", en="Fifty thousand lire.", space="wall", pace=1.12),
 dict(id="M05", who="BIANCA",  t=239.75, it="Svenimento compreso.", en="Fainting included.", space="wall", pace=1.08),
 dict(id="B22", same="B12", who="BIANCA",  t=250.75, it="Allora le condoglianze gliele devo fare io.", en="Then it is I who owe you condolences.", space="wall", pace=1.),
 dict(id="M06", who="ANZIANA", t=275.45, it="Condoglianze.", en="My condolences.", space="ground", pace=1.08),
 dict(id="M07", who="M1",      t=276.75, it="Condoglianze.", en="My condolences.", space="ground", pace=1.0),
 dict(id="M08", who="CIGLIO",  t=277.85, it="Condoglianze.", en="My condolences.", space="ground", pace=1.0),
 dict(id="M09", who="BIANCA",  t=286.55, it="Condoglianze.", en="My condolences.", space="ground", pace=1.12),
 dict(id="M10", who="LIDIA",   t=296.10, it="E quello, quanto prende?", en="And him? What's he charging?", space="ground", pace=1.02),
 dict(id="M11", who="BIANCA",  t=298.55, it="Niente.", en="Nothing.", space="ground", pace=1.10),
 dict(id="M12", who="BIANCA",  t=300.15, it="Quello è il vedovo.", en="That one is the widower.", space="ground", pace=1.12),
]
