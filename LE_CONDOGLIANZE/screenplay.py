"""
LE CONDOGLIANZE - screenplay.

The production brief refers to a supplied Italian screenplay, but no dialogue
text reached the production. These lines are original, written to the brief's
mandatory shot structure. Replace TEXT / PHON here to re-voice the film:
dialogue.py, facial_animation.py and the subtitles all read from this file.

t     = start of speech in seconds on the film timeline
space = acoustic space / microphone perspective used by the mixer
"""

LINES = [
 # --- in macchina ---------------------------------------------------------
 dict(id="L01", who="LIDIA",   t=9.35,  it="Piangere, diecimila. Svenire, quindici.",
      en="Weeping, ten thousand. Fainting, fifteen.", space="car", pace=1.00),
 dict(id="B01", who="BIANCA",  t=12.75, it="E la disperazione?",
      en="And despair?", space="car", pace=1.02),
 dict(id="L02", who="LIDIA",   t=14.55, it="Da moglie, o da amante?",
      en="As a wife, or as a mistress?", space="car", pace=1.00),
 dict(id="B02", who="BIANCA",  t=16.75, it="La moglie sono io.",
      en="I am the wife.", space="car_far", pace=1.10),
 dict(id="L03", who="LIDIA",   t=18.65, it="Allora amante. Ventimila, e perdo una scarpa.",
      en="Mistress, then. Twenty thousand, and I lose a shoe.", space="car_far", pace=1.00),
 # --- dentro la borsa -----------------------------------------------------
 dict(id="B03", who="BIANCA",  t=27.45, it="Lei pianga forte. Io guarderò chi piange piano.",
      en="You weep loudly. I shall watch who weeps quietly.", space="bag", pace=1.00),
 dict(id="L04", who="LIDIA",   t=31.80, it="E lui, com'era?",
      en="And him? What was he like?", space="bag", pace=1.02),
 # --- la fotografia -------------------------------------------------------
 dict(id="L05", who="LIDIA",   t=34.15, it="Bell'uomo. Chi l'ha scattata?",
      en="Handsome. Who took the picture?", space="car", pace=1.02),
 dict(id="B04", who="BIANCA",  t=36.65, it="Non io.",
      en="Not me.", space="car", pace=1.12),
 # --- lo specchietto ------------------------------------------------------
 dict(id="L06", who="LIDIA",   t=38.75, it="E se non piange nessuno?",
      en="And if nobody weeps?", space="car", pace=1.00),
 dict(id="B05", who="BIANCA",  t=40.75, it="Allora mi era fedele. Sarebbe imbarazzante.",
      en="Then he was faithful to me. It would be embarrassing.", space="car", pace=1.05),
 dict(id="B06", who="BIANCA",  t=44.45, it="Ventisei anni. Qualcuno l'avrà pur amato.",
      en="Twenty-six years. Somebody must have loved him.", space="car", pace=0.98),
 # --- il numero -----------------------------------------------------------
 dict(id="L07", who="LIDIA",   t=57.60, it="Vittorio! Amore mio!",
      en="Vittorio! My love!", space="far", pace=1.05, shout=True),
 dict(id="L08", who="LIDIA",   t=65.00, it="E ai bambini, chi glielo dice?",
      en="And who is going to tell the children?", space="far", pace=1.02, shout=True),
 # --- il muro -------------------------------------------------------------
 dict(id="B07", who="BIANCA",  t=100.10, it="Da quanto?",
      en="How long?", space="wall", pace=1.12),
 dict(id="A01", who="ALBERTO", t=101.90, it="Ventisei anni.",
      en="Twenty-six years.", space="wall", pace=1.12),
 dict(id="B08", who="BIANCA",  t=104.35, it="Anch'io.",
      en="So have I.", space="wall", pace=1.15),
 dict(id="B09", who="BIANCA",  t=107.85, it="Con lei rideva?",
      en="With you... did he laugh?", space="wall", pace=1.10),
 dict(id="A02", who="ALBERTO", t=109.95, it="Sempre.",
      en="Always.", space="wall", pace=1.15),
 dict(id="B10", who="BIANCA",  t=112.10, it="Venga. Le condoglianze si ricevono in due.",
      en="Come. Condolences are received by two.", space="wall", pace=0.98),
 # --- epilogo -------------------------------------------------------------
 dict(id="L09", who="LIDIA",   t=117.75, it="Signora?",
      en="Signora?", space="ground", pace=1.05),
]
