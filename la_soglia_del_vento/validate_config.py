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
    for f in uomo["blinks"]:
        check(inside(f, shots["III-c"]["frames"]), f"blink Uomo @{f} dentro ECU III-c")
    for f in donna["blinks"]:
        check(inside(f, shots["III-d"]["frames"]), f"blink Donna @{f} dentro ECU III-d")

    # Blocking: continuità posizioni e copertura
    for name, actor in c["actors"].items():
        if not isinstance(actor, dict) or "blocking" not in actor:
            continue
        bl = actor["blocking"]
        contiguous([b["frames"] for b in bl], f0, f1, f"blocking {name}")
        prev_end = None
        for b in bl:
            start = b.get("from", b.get("at"))
            if prev_end is not None and start != prev_end:
                errors.append(f"blocking {name}: salto di posizione {prev_end} -> {start} al frame {b['frames'][0]}")
            prev_end = b.get("to", b.get("at"))
            if "speed_ms" in b:
                dist = math.dist(b["from"], b["to"])
                secs = (b["frames"][1] - b["frames"][0] + 1) / fps
                check(abs(dist / secs - b["speed_ms"]) < 0.15,
                      f"{name}: velocità {dist / secs:.2f} m/s ≈ {b['speed_ms']} dichiarata")

    # Posizioni chiave
    st = c["set"]
    duel_u = next(b for b in uomo["blocking"] if b["action"] == "sosta_duello")["at"]
    d_pos = donna["blocking"][0]["at"]
    dist = math.dist(duel_u, d_pos)
    check(abs(dist - c["actors"]["duel_distance_m"]) < 0.1, f"distanza duello {dist:.2f} m ≈ 25 m")
    check(0 < st["balustrade"]["y"] - d_pos[1] <= 0.8, f"Donna a {st['balustrade']['y'] - d_pos[1]:.1f} m dalla balaustra")
    t_pos = tromb["blocking"][0]["at"]
    check(inside(t_pos[0], st["pier"]["x"]) and inside(t_pos[1], st["pier"]["y"]), "Trombettiere sul molo")
    wait = next(b for b in uomo["blocking"] if b["action"] == "attesa_portale")["frames"]
    check(wait[0] < st["portal"]["open_frames"][0] + 30 and wait[1] >= st["portal"]["open_frames"][1],
          "l'Uomo attende al portale finché non è aperto")
    check(st["portal"]["open_frames"][1] < next(b for b in uomo["blocking"] if b["action"] == "camminata")["frames"][0],
          "l'Uomo varca il portale dopo l'apertura completa")
    meet_u = uomo["blocking"][-1]["at"]
    check(abs(math.dist(meet_u, d_pos) - 1.65) < 0.3, f"distanza incontro {math.dist(meet_u, d_pos):.2f} m (profilo a due)")

    # Dolly zoom
    dz = shots["II"]["dolly_zoom"]
    f_start, f_end = shots["II"]["lens_mm"]
    d_end = dz["d0_m"] * f_end / f_start
    check(f_start == dz["f0_mm"], "dolly zoom: f0 coincide con la focale iniziale")
    ok.append(f"dolly zoom: distanza {dz['d0_m']} m -> {d_end:.2f} m (avanzamento relativo {dz['d0_m'] - d_end:.2f} m)")

    # Giostra / trombettiere / orologio entro gli atti sensati
    car = st["carousel"]
    check(car["rise_frames"][1] <= acts["V"]["frames"][1], "giostra emersa entro l'Atto V")
    check(inside(tromb["trumpet_raise_frames"][0], acts["V"]["frames"]), "tromba alzata nell'Atto V")
    lev = uomo["watch_levitation"]["frames"]
    check(inside(lev[0], acts["VI"]["frames"]), "orologio levita a partire dall'Atto VI")
    check(lev[1] <= acts["VI"]["frames"][1] + 40, "levitazione orologio chiusa intorno alla fine dell'Atto VI", warn=True)
    check(inside(donna["nod_frames"][0], (lev[0], lev[1])), "cenno della Donna durante la levitazione")

    # Voce fuori campo
    vo = c["voiceover"]
    cues = vo["cues"]
    for i, q in enumerate(cues):
        check(q["frame"] == round(q["time_s"] * fps), f"VO{q['id']}: frame {q['frame']} = {q['time_s']} s")
        words = len(q["text"].split())
        est = words / vo["est_words_per_s"]
        end = q["time_s"] + est
        limit = cues[i + 1]["time_s"] if i + 1 < len(cues) else vo["must_end_before_s"]
        check(end <= limit - 0.5, f"VO{q['id']}: {words} parole ≈ {est:.1f} s, fine ≈ {end:.1f} s (limite {limit} s)")
        shot = next(s for s in c["shots"] if inside(q["frame"], s["frames"]))
        if shot["id"] in ("III-c", "III-d"):
            warnings.append(f"VO{q['id']} cade sull'ECU {shot['id']}")
    check(round(cues[-1]["time_s"] * fps) <= acts["VIII"]["frames"][0], "VO5 parte sull'ultimo stacco (Atto VIII)")

    # QA stills
    stills = c["qa"]["stills"]
    covered = set()
    for s in stills:
        sh = shots[s["shot"]]
        check(inside(s["frame"], sh["frames"]), f"still @{s['frame']} dentro lo shot {s['shot']}")
        covered.add(sh["act"])
    check(covered == set(acts), f"still QA coprono tutti gli atti ({len(covered)}/{len(acts)})")
    q1133 = next(s for s in stills if s["frame"] == 1133)["frame"]
    check(abs(q1133 - donna["blinks"][0]) <= 3, "still 1133 cattura la palpebra della Donna in chiusura")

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
