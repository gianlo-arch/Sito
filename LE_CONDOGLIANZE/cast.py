"""The four principals and the mourners: reproducible character sheets as code."""
import numpy as np
import materials as mt, grooming as gr
from wardrobe import chest_hair, Human, sunglasses, earrings, trunks, headscarf, cassock_collar, stole

SPEC = {
 "BIANCA": dict(gender="female", age=49, weight=.36, muscle=.50, height=.60, prop=.85, detail={
    "cheek/lr-cheek-bones-incr": .75, "cheek/lr-cheek-volume-decr": .45, "cheek/lr-cheek-inner-decr": .25, "head/head-rectangular": .25, "head/head-diamond": .30,
    "chin/chin-width-decr": .15, "chin/chin-prominent-incr": .25, "nose/nose-hump-incr": .35, "nose/nose-scale-vert-incr": .25, "nose/nose-width2-decr": .45,
    "nose/nose-point-width-decr": .3, "eyes/lr-eye-eyefold-down": .25, "eyes/lr-eye-corner2-up": .20, "mouth/mouth-scale-horiz-incr": .18,
    "mouth/mouth-upperlip-volume-decr": .25, "neck/neck-scale-horiz-decr": .25, "head/head-fat-decr": .35, "mouth/mouth-laugh-lines-in": .55, "ears/lr-ear-wing-decr": .5, "ears/lr-ear-scale-decr": .35, "eyebrows/eyebrows-angle-up": .35, "torso/measure-shoulder-dist-decr": .45, "arms/lr-upperarm-shoulder-muscle-decr": .5, "torso/torso-scale-horiz-decr": .15}),
 "LIDIA": dict(gender="female", age=29, weight=.40, muscle=.48, height=.50, prop=.85, detail={
    "head/head-oval": .45, "cheek/lr-cheek-volume-incr": .18, "cheek/lr-cheek-bones-incr": .30, "eyes/lr-eye-scale-incr": .45, "eyes/lr-eye-height2-incr": .25,
    "nose/nose-point-up": .22, "nose/nose-scale-horiz-decr": .22, "nose/nose-width3-decr": .2, "mouth/mouth-lowerlip-volume-incr": .55, "mouth/mouth-upperlip-volume-incr": .50,
    "mouth/mouth-cupidsbow-incr": .5, "mouth/mouth-scale-horiz-incr": .22, "chin/chin-width-decr": .30, "chin/chin-jaw-drop-decr": .15, "neck/neck-scale-horiz-decr": .2}),
 "ALBERTO": dict(gender="male", age=66, weight=.46, muscle=.42, height=.55, prop=.70, detail={
    "head/head-rectangular": .40, "cheek/lr-cheek-bones-incr": .40, "cheek/lr-cheek-volume-decr": .30, "nose/nose-hump-incr": .45, "nose/nose-scale-vert-incr": .35,
    "nose/nose-width2-decr": .2, "eyes/lr-eye-bag-incr": .35, "eyes/lr-eye-eyefold-down": .40, "eyebrows/eyebrows-trans-down": .15, "mouth/mouth-laugh-lines-in": .5,
    "chin/chin-width-incr": .15, "ears/lr-ear-scale-incr": .25, "mouth/mouth-upperlip-height-decr": .2, "torso/measure-shoulder-dist-decr": .40, "arms/lr-upperarm-shoulder-muscle-decr": .4}),
 "VITTORIO": dict(hairline=(.053, 0.), gender="male", age=54, weight=.90, muscle=.46, height=.50, prop=.45, detail={
    "head/head-round": .30, "head/head-fat-incr": .35, "cheek/lr-cheek-volume-incr": .4, "nose/nose-scale-horiz-incr": .3, "nose/nose-scale-vert-incr": .2,
    "mouth/mouth-scale-horiz-incr": .3, "chin/chin-width-incr": .3, "mouth/mouth-dimples-in": .4, "neck/neck-double-incr": .35, "stomach/stomach-pregnant-incr": .42, "stomach/stomach-tone-decr": .6}),
}
SILK = lambda: mt.cloth("BIANCA.silk", "060507", "0a090c", rough=.70, sheen=.16, folds=.55, spec=.24, weave=1500)

def bianca(sub=1):
    h = Human("BIANCA", SPEC["BIANCA"]); h.body("dcb498", hands=False, scalp="1d100a", sub=sub, blush="b8685a", lips="8c453d", lip_gloss=.42, lids="9c7462", sss=.11)
    h.eyes("66552f"); h.mouth_in(); h.lashes(L=1.0); h.brows("2a1a11", 1.12, 330, .95, dz=-.0016)
    h.hair(gr.low_bun, mt.hair("BIANCA.hairm", "170c07", rough=.24, grey=.03))
    h.dress(SILK(), hem=.36, neck=(.030, .0), sleeve=.99, belt=mt.cloth("BIANCA.belt", "08080a", rough=.35, sheen=.1, folds=.2))
    h.gloves(mt.leather("LC.glove", "0b0a0a", .40, 1.6, .8)); h.stockings(mt.stocking("BIANCA.stock", "17100e")); h.shoes(mt.leather("BIANCA.shoe", "0a0909", .22, coat=.6), heel=.045)
    earrings(h, mt.simple("LC.pearl", "efe6d8", .16, coat=1., spec=.6)); return h

def lidia(sub=1, sway=True):
    h = Human("LIDIA", SPEC["LIDIA"]); h.body("e0ab86", sub=sub, scalp="2a140a", fore_from=.55, blush="cf6f5c", lips="b01226", lip_gloss=.24, lids="4f6a72", smudge=.55, freckle=.12, sss=.13)
    h.eyes("3a2210"); h.mouth_in(); h.lashes(L=1.35, up=120, lo=60); h.brows("3a2013", .55, 170, 1.5)
    h.hair(gr.seventies_flip, mt.hair("LIDIA.hairm", "2b130a", rough=.28), sway=sway, r0=.00011)
    h.dress(mt.cloth("LIDIA.crepe", "100e11", "1a161b", rough=.74, sheen=.25, folds=.55, weave=1100), hem=.545, neck=(.03, .01), vneck=.115, sleeve=.62, flare=.06)
    h.stockings(mt.stocking("LIDIA.stock", "2b1c16", "dba888")); h.shoes(mt.leather("LIDIA.shoe", "0c0a0a", .26, coat=.6), heel=.040); return h

def alberto(sub=1):
    h = Human("ALBERTO", SPEC["ALBERTO"]); h.body("d3a081", sub=sub, scalp="8d8780", blush="b4614e", sss=.10)
    h.eyes("4b3a22"); h.mouth_in(); h.lashes("3a332e", .7, 50, 25); h.brows("6f685f", 1.35, 250, .6)
    h.hair(gr.combed_back, mt.hair("ALBERTO.hairm", "9f968a", rough=.26), r0=.00011, length=.085, volume=.012, recede=.010)
    h.suit(mt.cloth("ALBERTO.wool", "6a4c33", "4a3220", rough=.90, sheen=.35, twill=True), mt.cloth("ALBERTO.shirt", "e9dcc0", "d9c9a8", rough=.75, sheen=.15, folds=.5),
           mt.cloth("ALBERTO.tie", "2f1a10", "46291a", rough=.45, sheen=.2, folds=.2, twill=True)); h.shoes(mt.leather("ALBERTO.shoe", "2e170c", .30, coat=.5), male=True); return h

def vittorio(sub=1):
    h = Human("VITTORIO", SPEC["VITTORIO"]); h.body("c98a62", legs="nude", sub=sub, scalp="0d0907", blush="a9543f", sss=.12)
    h.eyes("33200f"); h.mouth_in(); h.lashes("120c08", .8, 60, 30); h.brows("130c08", 1.3, 270, .5)
    h.hair(gr.combed_back, mt.hair("VITTORIO.hairm", "0d0907", rough=.30), length=.050, volume=.011, recede=.0, h0=.053); chest_hair(h); trunks(h, mt.cloth("VITTORIO.trunks", "8e1f16", "6f150f", rough=.7, folds=.5)); return h

# --------------------------------------------------------------------------- the mourners
BLACKW = lambda k=0: [mt.cloth("CROWD.crepe", "0e0d0f", "17151a", rough=.72, sheen=.3, folds=1.0), mt.cloth("CROWD.wool", "141316", "0c0b0d", rough=.9, sheen=.4, folds=.9), mt.cloth("CROWD.jersey", "0d0c10", "17161b", rough=.78, sheen=.3, folds=.8)][k % 3]
SUITS = lambda k=0: [mt.cloth("CROWD.suit0", "17171a", "0e0e10", rough=.9, sheen=.3, twill=True), mt.cloth("CROWD.suit1", "24252a", "18191c", rough=.9, sheen=.3, twill=True), mt.cloth("CROWD.suit2", "1c1815", "120f0d", rough=.9, sheen=.3, twill=True)][k % 3]
_W = lambda age, w=.45, ht=.45, **d: dict(gender="female", age=age, weight=w, muscle=.45, height=ht, prop=.6, detail=d)
_M = lambda age, w=.5, ht=.5, **d: dict(gender="male", age=age, weight=w, muscle=.5, height=ht, prop=.6, detail=d)
def D(**k): return {n.replace("__", "/").replace("_", "-"): v for n, v in k.items()}
CROWD = {
 "ANZIANA":  dict(spec=dict(_W(84, .52, .22), detail=D(cheek__lr_cheek_volume_decr=.7, cheek__lr_cheek_inner_decr=.6, nose__nose_hump_incr=.6, nose__nose_scale_vert_incr=.55, nose__nose_point_down=.5, chin__chin_prominent_incr=.45, mouth__mouth_laugh_lines_in=1., eyes__lr_eye_bag_incr=.8, eyes__lr_eye_eyefold_down=.7, mouth__mouth_upperlip_volume_decr=.7, mouth__mouth_lowerlip_volume_decr=.5)), tone="d2a283", hair=("bun", "a39d95"), scarf=True, hem=.24, stock="1a1310"),
 "CIGLIO":   dict(spec=dict(_W(28, .34, .6), detail=D(cheek__lr_cheek_bones_incr=.65, head__head_oval=.4, eyes__lr_eye_corner2_up=.45, nose__nose_scale_horiz_decr=.3, mouth__mouth_upperlip_volume_incr=.3, chin__chin_width_decr=.35)), tone="d6a07c", hair=("bun", "0e0806"), lips="8d2430", hem=.40, neck=(.05, .02), pearls=True, stock="1a1310"),
 "CALZA":    dict(spec=dict(_W(27, .38, .55), detail=D(head__head_round=.3, eyes__lr_eye_scale_incr=.3, nose__nose_point_up=.35)), tone="dba684", hair=("flip", "6b4626"), lips="b5474a", hem=.545, sleeve=.95, stock="100a09"),
 "RISATA":   dict(spec=dict(_W(25, .46, .4), detail=D(head__head_round=.55, cheek__lr_cheek_volume_incr=.6, eyes__lr_eye_scale_incr=.35, nose__nose_point_up=.5, mouth__mouth_scale_horiz_incr=.35, mouth__mouth_dimples_in=.4)), tone="d9a07c", hair=("flip", "4a1d0c"), lips="b23a3c", hem=.47, sleeve=.95, freckle=.5, stock="2b1c16"),
 "OCCHIALI": dict(spec=dict(_W(46, .42, .5), detail=D(cheek__lr_cheek_bones_incr=.5, head__head_rectangular=.3, nose__nose_scale_vert_incr=.3)), tone="d9a582", hair=("bun", "2c1a10"), lips="9c2b2e", hem=.38, glasses=True, stock="1a1310", pearls=True),
 "F1": dict(spec=_W(55, .62, .35), tone="d6a383", hair=("bun", "3a2a20"), hem=.32, stock="1a1310"), "F2": dict(spec=_W(38, .48, .5), tone="dba988", hair=("flip", "1a0f0a"), hem=.42, lips="9c2b2e", stock="1a1310"),
 "F3": dict(spec=_W(67, .55, .3), tone="d4a081", hair=("bun", "7d766e"), hem=.27, scarf=True, stock="1a1310"), "F4": dict(spec=_W(33, .36, .55), tone="e0b08e", hair=("bun", "5b3a1f"), hem=.44, lips="a83238", stock="1a1310"),
 "M1": dict(spec=_M(48, .55, .55), tone="c89472", hair=("comb", "15100c"), suit=0), "M2": dict(spec=_M(62, .62, .45), tone="cd9a7a", hair=("comb", "77726c"), suit=1), "M3": dict(spec=_M(35, .46, .6), tone="c58f6b", hair=("comb", "1b110a"), suit=2),
 "M4": dict(spec=_M(55, .5, .5), tone="cb977a", hair=("comb", "3b332c"), suit=0), "M5": dict(spec=_M(72, .45, .4), tone="d0a084", hair=("comb", "b9b4ac"), suit=1), "M6": dict(spec=_M(41, .66, .5), tone="c08a68", hair=("comb", "0e0a08"), suit=0),
 "TAMBURO": dict(spec=_M(54, .78, .40), tone="cf9672", hair=("comb", "1a120c"), suit=1), "TUBA": dict(spec=_M(60, .70, .55), tone="cc9877", hair=("comb", "6d675f"), suit=1),
 "TROMBONE": dict(spec=_M(36, .42, .62), tone="c68f6c", hair=("comb", "20140c"), suit=1), "CLARINETTO": dict(spec=_M(68, .40, .36), tone="d2a487", hair=("comb", "a8a29a"), suit=1),
 "PRETE": dict(spec=_M(64, .60, .42), tone="d2a083", hair=("comb", "8b867f"), cassock=True),
}
HERO = ("ANZIANA", "CIGLIO", "CALZA", "RISATA", "OCCHIALI")
def mourner(key, sub=1, sway=False):
    c = CROWD[key]; sp = c["spec"]; male = sp["gender"] == "male"; sp = dict(sp, hairline=(.058, 0., .024)) if c["hair"][0] == "bun" else sp; h = Human(key, sp); H = c["hair"]; dark = H[1]
    h.body(c["tone"], sub=sub, scalp=dark, blush="b8604f", lips=c.get("lips"), sss=.10, freckle=c.get("freckle", 0.), **(dict(hands=True, fore_from=.62) if not male else {}))
    h.eyes("3a2513"); h.mouth_in(); h.lashes(L=.8 if male else 1.15); h.brows(dark if key != "ANZIANA" else "8d867d", 1.25 if male else .75, 240 if male else 190, .6 if male else 1.2)
    hm = mt.hair(key + ".hairm", H[1], rough=.28); thin = dict(length=.075, volume=.010, recede=.004 + .0006 * max(0, sp["age"] - 45))
    if key == "ANZIANA" or key == "F3": h.groom = gr.Groom(h.c, 3)
    elif H[0] == "comb": h.hair(gr.combed_back, hm, r0=.00011, **thin)
    elif H[0] == "bun": h.hair(gr.low_bun, hm, sway=sway, r0=.0001, temple=.026)
    else: h.hair(gr.seventies_flip, hm, sway=sway, r0=.0001)
    if c.get("scarf"): headscarf(h, mt.cloth("CROWD.scarf", "0d0c0d", "181618", rough=.75, sheen=.3, folds=1.2))
    if c.get("cassock"):
        top = h.dress(mt.cloth("CROWD.cassock", "0b0a0b", "131113", rough=.8, sheen=.3), hem=.09, neck=(.0, -.01), sleeve=1.0, belt=mt.cloth("CROWD.sash", "120f12", rough=.5)); cassock_collar(h, mt.simple("CROWD.white", "ece8de", .6))
        s_ = top; stole(h, mt.cloth("CROWD.stole", "4b1f57", "35143f", rough=.55, sheen=.4, folds=.3), s_); h.stockings(mt.simple("CROWD.blacksock", "0a0a0a", .9)); h.shoes(mt.leather("CROWD.mshoe", "0c0a09", .35, coat=.4), male=True)
    elif male:
        h.suit(SUITS(c["suit"]), mt.cloth("CROWD.shirt", "e6e2d8", "d6d2c8", rough=.75, sheen=.15, folds=.5), mt.cloth("CROWD.tie", "0c0b0d", "141216", rough=.5, sheen=.2, folds=.2)); h.shoes(mt.leather("CROWD.mshoe", "0c0a09", .35, coat=.4), male=True)
    else:
        k = sum(map(ord, key)); h.dress(BLACKW(k), hem=c["hem"], neck=c.get("neck", (.028, 0.)), sleeve=c.get("sleeve", .99), belt=mt.cloth("CROWD.belt", "08080a", rough=.4) if k % 2 else None)
        h.stockings(mt.stocking("CROWD.st" + c["stock"], c["stock"], "dba888")); h.shoes(mt.leather("CROWD.wshoe", "0b0a0a", .3, coat=.5), heel=.035 if sp["age"] < 60 else .0)
        if c.get("pearls"): earrings(h, mt.simple("LC.pearl", "efe6d8", .16, coat=1., spec=.6))
    return h

def black_glasses(name="BIANCA.glasses", smoke=.05):
    g = mt.G(name + ".lensm")
    if g.fresh:                                                             # smoked glass: mostly mirror and darkness, the eyes barely read through
        fr = g.math("MULTIPLY_ADD", g.math("POWER", g.new("ShaderNodeLayerWeight", 1, Blend=.5), 4.0), .88, .07); a = g.new("ShaderNodeBsdfTransparent", 0, Color=(smoke, smoke * .92, smoke * .82, 1)); b = g.new("ShaderNodeBsdfAnisotropic", 0, Roughness=.015, Color=(1, 1, 1, 1)); g.done(g.new("ShaderNodeMixShader", 0, i0=fr, i1=a, i2=b))
    return sunglasses(name, mt.simple("LC.acetate", "0a0808", .14, coat=.8), g.m, w=.0305, h=.0265)
def wear_glasses(h, root, dy=-.021, dz=-.002):
    """Seat glasses on the nose, rigid with the head."""
    import bpy; root.location = h.eyec + np.array([0, h.nose[1] * 0, 0]); n = h.skin.P; m = (np.abs(n[:, 0]) < .004) & (np.abs(n[:, 2] - h.eyec[2] - .002) < .006); root.location = (0, float(n[m][:, 1].min()) - .0045, float(h.eyec[2]) + dz); bpy.context.view_layer.update(); gr.bone_parent(root, h.arm, "head"); return root
