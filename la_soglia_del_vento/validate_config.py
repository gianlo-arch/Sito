#!/usr/bin/env python3
"""Valida config/production.json: coerenza di tempi, atti, inquadrature, cue e blocking."""
import json
import math
import sys
from pathlib import Path

CFG = Path(__file__).parent / "config" / "production.json"
errors, warnings, ok = [], [], []


def check(cond, msg, warn=False):
    if cond:
        ok.append(msg)
    else:
        (warnings if warn else errors).append(msg)


def contiguous(ranges, start, end, label):
    """Verifica che gli intervalli coprano [start, end] senza buchi né sovrapposizioni."""
    cur = start
    for a, b in ranges:
        if a != cur:
            errors.append(f"{label}: atteso inizio {cur}, trovato {a}")
            return False
        if b < a:
            errors.append(f"{label}: intervallo invertito {a}-{b}")
            return False
        cur = b + 1
    if cur - 1 != end:
        errors.append(f"{label}: termina a {cur - 1}, atteso {end}")
        return False
    ok.append(f"{label}: copertura continua {start}-{end}")
    return True


def inside(f, rng):
    return rng[0] <= f <= rng[1]


def main():
    c = json.loads(CFG.read_text(encoding="utf-8"))
    fmt = c["format"]
    fps, f0, f1 = fmt["fps"], fmt["frame_start"], fmt["frame_end"]

    # Formato
    check((f1 - f0 + 1) / fps == fmt["duration_s"], f"durata {fmt['duration_s']} s = {f1 - f0 + 1} frame @ {fps} fps")
    w, h = fmt["resolution"]
    check(abs(w / h - fmt["aspect"]) < 0.01, f"aspect {w}x{h} = {w / h:.3f} ≈ {fmt['aspect']}")
    check(w % 2 == 0 and h % 2 == 0, "risoluzione pari (richiesta da yuv420p)")

    # Atti e inquadrature
    acts = {a["id"]: a for a in c["acts"]}
    contiguous([a["frames"] for a in c["acts"]], f0, f1, "atti")
    contiguous([s["frames"] for s in c["shots"]], f0, f1, "inquadrature")
    shots = {s["id"]: s for s in c["shots"]}
    for s in c["shots"]:
        a = acts[s["act"]]["frames"]
        check(a[0] <= s["frames"][0] and s["frames"][1] <= a[1], f"shot {s['id']} dentro l'atto {s['act']}")
    # Montaggio v5: tagli contigui; un taglio che riusa un setup cade dentro il suo intervallo
    contiguous([e["f"] for e in c["edit"]], f0, f1, "tagli del montaggio")
    for e in c["edit"]:
        if "setup" in e:
            check(shots[e["setup"]]["move"] == "fisso" or
                  (inside(e["f"][0], shots[e["setup"]]["frames"]) and inside(e["f"][1], shots[e["setup"]]["frames"])),
                  f"taglio {e['id']} dentro il setup {e['setup']}")
        else:
            check(e["cam"] in ("occhi", "volto", "basso", "fianco", "spalla", "mano"), f"ricetta {e['id']}")
            check(e["who"] in c["actors"] and e.get("to", e["who"]) in c["actors"], f"attori del taglio {e['id']}")
    cams = [s["camera"] for s in c["shots"]]
    check(len(cams) == len(set(cams)), "una camera per inquadratura (stacchi netti via marker)")

    # Sezioni musicali allineate agli atti
    contiguous([m["frames"] for m in c["music"]["sections"]], f0, f1, "sezioni musicali")
    act_starts = {a["frames"][0] for a in c["acts"]}
    for m in c["music"]["sections"]:
        check(m["frames"][0] in act_starts, f"musica {m['frames']} parte su un inizio d'atto")
    for t in c["music"]["sections"][2]["timpani_hits"]:
        check(any(s["frames"][0] == t for s in c["shots"]), f"timpano @{t} cade su uno stacco")

    # Fade
    check(fmt["fade_out"][1] == f1, "fade-out termina all'ultimo frame")
    check(inside(fmt["fade_out"][0], shots["VIII"]["frames"]), "fade-out dentro l'Atto VIII")

    # Blink negli ECU giusti
    uomo, donna, tromb = (c["actors"][k] for k in ("uomo", "donna", "trombettiere"))
    story = c["story"]
    cx, cy = story["rose_center"]
    R = story["duel_radius_m"]

    def arcpos(th):
        return [round(cx + R * math.cos(math.radians(th)), 3), round(cy + R * math.sin(math.radians(th)), 3)]

    def ends(b):
        if "arc" in b:
            return arcpos(b["arc"][0]), arcpos(b["arc"][1])
        return b.get("from", b.get("at")), b.get("to", b.get("at"))

    for f in uomo["blinks"]:
        check(inside(f, shots["III-c"]["frames"]), f"blink Uomo @{f} dentro ECU III-c")
    for f in tromb["blinks"]:
        check(inside(f, shots["III-d"]["frames"]), f"blink Trombettiere @{f} dentro ECU III-d")

    # Blocking: continuità (salti ammessi solo sugli stacchi), velocità, ingombri
    st = c["set"]
    cut_frames = {s["frames"][0] for s in c["shots"]}
    bench = st["bench"]["pos"][:2]
    for name, actor in c["actors"].items():
        if not isinstance(actor, dict) or "blocking" not in actor:
            continue
        bl = actor["blocking"]
        contiguous([b["frames"] for b in bl], f0, f1, f"blocking {name}")
        prev_end, vmax = None, 0.0
        for b in bl:
            p0, p1 = ends(b)
            if prev_end is not None and math.dist(p0, prev_end) > 0.05:
                if b["frames"][0] in cut_frames:
                    warnings.append(f"{name}: riposizionamento sullo stacco @{b['frames'][0]}")
                else:
                    errors.append(f"blocking {name}: salto {prev_end} -> {p0} al frame {b['frames'][0]}")
            prev_end = p1
            secs = (b["frames"][1] - b["frames"][0] + 1) / fps
            dist = math.dist(p0, p1) if "arc" not in b else math.radians(abs(b["arc"][1] - b["arc"][0])) * R
            v = dist / secs
            vmax = max(vmax, v)
            lim = 3.2 if "corsa" in b["action"] else 1.6 if b["action"] != "spinto_dal_vento" else 2.5
            check(v <= lim, f"{name} {b['action']}: {v:.2f} m/s (limite {lim})")
            for q in (p0, p1):
                if st["piazza"]["y"][0] < q[1] < st["balustrade"]["y"]:
                    check(st["piazza"]["x"][0] + 0.8 < q[0] < st["piazza"]["x"][1] - 0.8, f"{name} dentro la piazza a {q}")
                    check(math.dist(q, bench) > 1.2, f"{name} lontano dalla panchina a {q}")
        ok.append(f"{name}: velocità massima {vmax:.2f} m/s")

    def at(actor, f):
        for b in actor["blocking"]:
            if b["frames"][0] <= f <= b["frames"][1]:
                p0, p1 = ends(b)
                u = (f - b["frames"][0]) / max(1, b["frames"][1] - b["frames"][0])
                return [p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u]

    # Posizioni chiave della storia
    dd = math.dist(at(uomo, 721), at(tromb, 721))
    check(abs(dd - c["actors"]["duel_distance_m"]) < 0.1, f"distanza di duello {dd:.2f} m")
    d_pos = donna["blocking"][0]["at"]
    check(0 < st["balustrade"]["y"] - d_pos[1] <= 0.8, f"Donna a {st['balustrade']['y'] - d_pos[1]:.1f} m dalla balaustra")
    t_end = tromb["blocking"][-1]["at"]
    check(inside(t_end[0], st["pier"]["x"]) and inside(t_end[1], st["pier"]["y"]), "Trombettiere sul molo nel finale")
    check(inside(at(uomo, 1)[1], st["corridor"]["y"]) and inside(at(tromb, 1)[1], st["corridor"]["y"]),
          "Uomo e Trombettiere nel corridoio all'inizio")
    run = next(b for b in uomo["blocking"] if b["action"] == "corsa" and b["frames"][0] > 300)["frames"][0]
    op = st["portal"]["open_frames"]
    check(run >= (op[0] + op[1]) / 2, f"l'Uomo varca il portale (@{run}) a battente almeno mezzo aperto")
    tp = next(f for f in range(f0, f1 + 1) if at(tromb, f)[1] >= 0)
    check(tp > run, f"il Trombettiere esce dal portale (@{tp}) dopo l'Uomo")
    dz_ = math.dist(at(uomo, 2400), at(donna, 2400))
    check(0.6 < dz_ < 1.6, f"la Donna davanti all'Uomo nel tempo fermo ({dz_:.2f} m)")

    # Dolly zoom
    dz = shots["II"]["dolly_zoom"]
    f_start, f_end = shots["II"]["lens_mm"]
    d_end = dz["d0_m"] * f_end / f_start
    check(f_start == dz["f0_mm"], "dolly zoom: f0 coincide con la focale iniziale")
    ok.append(f"dolly zoom: distanza {dz['d0_m']} m -> {d_end:.2f} m (avanzamento relativo {dz['d0_m'] - d_end:.2f} m)")

    # Giostra, tromba, orologio, tempo fermo
    car = st["carousel"]
    fr = story["freeze"]
    tr = tromb["trumpet"]
    w = uomo["watch"]
    check(car["rise_frames"][1] <= acts["V"]["frames"][1], "giostra emersa entro l'Atto V")
    check(tr["raise_frames"][1] < tr["blow_frames"][0], "tromba alzata prima dello squillo")
    trumpet_music = c["music"]["sections"][4]["content"]
    check(any(x.endswith(f"@{tr['blow_frames'][0]}") for x in trumpet_music), "squillo sincronizzato con la tromba in partitura")
    check(w["open_frame"] < fr[0] and inside(fr[0], acts["V"]["frames"]), "orologio aperto prima del tempo fermo (Atto V)")
    check(inside(w["to_woman_frame"], fr), "la Donna prende l'orologio a tempo fermo")
    check(fr[1] == acts["VI"]["frames"][1], "il tempo riparte allo stacco dell'Atto VII")
    check(inside(uomo["hat_off"]["frame"], (tr["blow_frames"][0], fr[0])), "il cappello vola durante la raffica")
    ecu = [shots["III-c"]["frames"], shots["III-d"]["frames"]]
    for k in story["cartelli"]:
        check(not any(inside(k["frames"][0], e) or inside(k["frames"][1], e) for e in ecu), f"cartello @{k['frames'][0]} fuori dagli ECU")

    # Voce fuori campo (disattivata)
    vo = c["voiceover"]
    check(not vo.get("enabled", True) and not vo["cues"], "voce fuori campo disattivata, nessuna battuta")

    # QA stills
    stills = c["qa"]["stills"]
    covered = set()
    for s in stills:
        sh = shots[s["shot"]]
        check(inside(s["frame"], sh["frames"]), f"still @{s['frame']} dentro lo shot {s['shot']}")
        covered.add(sh["act"])
    check(covered == set(acts), f"still QA coprono tutti gli atti ({len(covered)}/{len(acts)})")

    # Seed unici
    flat = [v for k, v in c["seeds"].items() if isinstance(v, int)] + list(c["seeds"]["ai_per_act"].values())
    check(len(flat) == len(set(flat)), "seed tutti distinti")
    check(set(c["seeds"]["ai_per_act"]) == set(acts), "un seed AI per ogni atto")

    # Report
    print(f"\n✔ {len(ok)} controlli superati")
    for m in ok:
        print("  ✔", m)
    if warnings:
        print(f"\n⚠ {len(warnings)} avvisi")
        for m in warnings:
            print("  ⚠", m)
    if errors:
        print(f"\n✘ {len(errors)} errori")
        for m in errors:
            print("  ✘", m)
        sys.exit(1)
    print("\nCONFIG VALIDO")


if __name__ == "__main__":
    main()
