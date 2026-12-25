"""The four principals and the mourners: reproducible character sheets as code."""
import numpy as np
import materials as mt, grooming as gr
from wardrobe import Human, sunglasses, earrings, trunks

SPEC = {
 "BIANCA": dict(gender="female", age=49, weight=.36, muscle=.50, height=.60, prop=.85, detail={
    "cheek/lr-cheek-bones-incr": .75, "cheek/lr-cheek-volume-decr": .45, "cheek/lr-cheek-inner-decr": .25, "head/head-rectangular": .25, "head/head-diamond": .30,
    "chin/chin-width-decr": .15, "chin/chin-prominent-incr": .25, "nose/nose-hump-incr": .35, "nose/nose-scale-vert-incr": .25, "nose/nose-width2-decr": .45,
    "nose/nose-point-width-decr": .3, "eyes/lr-eye-eyefold-down": .25, "eyes/lr-eye-corner2-up": .20, "mouth/mouth-scale-horiz-incr": .18,
    "mouth/mouth-upperlip-volume-decr": .25, "neck/neck-scale-vert-incr": .35, "neck/neck-scale-horiz-decr": .25, "head/head-fat-decr": .35, "mouth/mouth-laugh-lines-in": .45, "eyebrows/eyebrows-angle-up": .35}),
 "LIDIA": dict(gender="female", age=29, weight=.40, muscle=.48, height=.50, prop=.85, detail={
    "head/head-oval": .45, "cheek/lr-cheek-volume-incr": .18, "cheek/lr-cheek-bones-incr": .30, "eyes/lr-eye-scale-incr": .45, "eyes/lr-eye-height2-incr": .25,
    "nose/nose-point-up": .22, "nose/nose-scale-horiz-decr": .22, "nose/nose-width3-decr": .2, "mouth/mouth-lowerlip-volume-incr": .55, "mouth/mouth-upperlip-volume-incr": .50,
    "mouth/mouth-cupidsbow-incr": .5, "mouth/mouth-scale-horiz-incr": .22, "chin/chin-width-decr": .30, "chin/chin-jaw-drop-decr": .15, "neck/neck-scale-horiz-decr": .2}),
 "ALBERTO": dict(gender="male", age=66, weight=.46, muscle=.42, height=.55, prop=.70, detail={
    "head/head-rectangular": .40, "cheek/lr-cheek-bones-incr": .40, "cheek/lr-cheek-volume-decr": .30, "nose/nose-hump-incr": .45, "nose/nose-scale-vert-incr": .35,
    "nose/nose-width2-decr": .2, "eyes/lr-eye-bag-incr": .35, "eyes/lr-eye-eyefold-down": .40, "eyebrows/eyebrows-trans-down": .15, "mouth/mouth-laugh-lines-in": .5,
    "chin/chin-width-incr": .15, "ears/lr-ear-scale-incr": .25, "mouth/mouth-upperlip-height-decr": .2}),
 "VITTORIO": dict(gender="male", age=54, weight=.74, muscle=.46, height=.50, prop=.45, detail={
    "head/head-round": .30, "head/head-fat-incr": .35, "cheek/lr-cheek-volume-incr": .4, "nose/nose-scale-horiz-incr": .3, "nose/nose-scale-vert-incr": .2,
    "mouth/mouth-scale-horiz-incr": .3, "chin/chin-width-incr": .3, "mouth/mouth-dimples-in": .4, "neck/neck-double-incr": .35, "stomach/stomach-pregnant-incr": .15}),
}
SILK = lambda: mt.cloth("BIANCA.silk", "0c0b0d", "141217", rough=.66, sheen=.22, folds=1.0, spec=.28, weave=1500)

def bianca(sub=1):
    h = Human("BIANCA", SPEC["BIANCA"]); h.body("e4bfa4", hands=False, scalp="1d100a", sub=sub, blush="b8685a", lips="8f3a35", lip_gloss=.42, lids="7a5a50", sss=.11)
    h.eyes("4a3118"); h.mouth_in(); h.lashes(L=1.0); h.brows("20130c", .85, 280, 1.25)
    h.hair(gr.low_bun, mt.hair("BIANCA.hairm", "170c07", rough=.24, grey=.03))
    h.dress(SILK(), hem=.36, neck=(.030, .0), sleeve=.99, belt=mt.cloth("BIANCA.belt", "08080a", rough=.35, sheen=.1, folds=.2))
    h.gloves(mt.leather("LC.glove", "0b0a0a", .40, 1.6, .8)); h.stockings(mt.stocking("BIANCA.stock", "17100e")); h.shoes(mt.leather("BIANCA.shoe", "0a0909", .22, coat=.6), heel=.045)
    earrings(h, mt.simple("LC.pearl", "efe6d8", .16, coat=1., spec=.6)); return h

def lidia(sub=1, sway=True):
    h = Human("LIDIA", SPEC["LIDIA"]); h.body("e0ab86", sub=sub, scalp="2a140a", fore_from=.55, blush="cf6f5c", lips="b01226", lip_gloss=.24, lids="4f6a72", smudge=.55, freckle=.12, sss=.13)
    h.eyes("3a2210"); h.mouth_in(); h.lashes(L=1.35, up=120, lo=60); h.brows("3a2013", .6, 230, 1.5)
    h.hair(gr.seventies_flip, mt.hair("LIDIA.hairm", "2b130a", rough=.28), sway=sway, r0=.00011)
    h.dress(mt.cloth("LIDIA.crepe", "100e11", "1a161b", rough=.62, sheen=.3, folds=1.1, weave=1100), hem=.545, neck=(.03, .01), vneck=.115, sleeve=.62, flare=.06)
    h.stockings(mt.stocking("LIDIA.stock", "2b1c16", "dba888")); h.shoes(mt.leather("LIDIA.shoe", "0c0a0a", .26, coat=.6), heel=.040); return h

def alberto(sub=1):
    h = Human("ALBERTO", SPEC["ALBERTO"]); h.body("d3a081", sub=sub, scalp="8d8780", blush="b4614e", sss=.10)
    h.eyes("4b3a22"); h.mouth_in(); h.lashes("3a332e", .7, 50, 25); h.brows("8c857c", 1.25, 330, .6)
    h.hair(gr.combed_back, mt.hair("ALBERTO.hairm", "8f8b86", rough=.26), r0=.00011, length=.085, volume=.012, recede=.012)
    h.suit(mt.cloth("ALBERTO.wool", "6a4c33", "4a3220", rough=.90, sheen=.35, twill=True), mt.cloth("ALBERTO.shirt", "e9dcc0", "d9c9a8", rough=.75, sheen=.15, folds=.5),
           mt.cloth("ALBERTO.tie", "2f1a10", "46291a", rough=.45, sheen=.2, folds=.2, twill=True)); h.shoes(mt.leather("ALBERTO.shoe", "2e170c", .30, coat=.5), male=True); return h

def vittorio(sub=1):
    h = Human("VITTORIO", SPEC["VITTORIO"]); h.body("c98a62", legs="nude", sub=sub, scalp="0d0907", blush="a9543f", sss=.12)
    h.eyes("33200f"); h.mouth_in(); h.lashes("120c08", .8, 60, 30); h.brows("130c08", 1.45, 360, .5)
    h.hair(gr.combed_back, mt.hair("VITTORIO.hairm", "0d0907", rough=.30), length=.050, volume=.009, recede=.008); trunks(h, mt.cloth("VITTORIO.trunks", "8e1f16", "6f150f", rough=.7, folds=.5)); return h
