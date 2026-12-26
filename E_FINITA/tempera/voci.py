"""Cuts the takes into lines: voci/<line>.wav, and voci/voci.json with length and loudness. TAKES: file, start, end -> speaker, line."""
import sys; A0 = sys.argv[1:]; sys.argv = ["x"]; sys.path.insert(0, "/home/user/Sito/LE_CONDOGLIANZE")
import json, numpy as np, soundfile as sf
from parole import load, phrases, words, f0
from voices import tighten
from corto import chiave, LINES, VOCI
SR = 48000; D, E, F = "dialogo", "lavatrice", "finale"
TAKES = [(D, .40, 1.70, "N", "È andata via?"), (D, 2.40, 3.10, "T", "Chi?"), (D, 3.66, 7.00, "N", "Ecco. Comincia sempre così."), (D, 7.70, 8.95, "T", "Così come?"), (D, 9.22, 14.85, "N", "Io ti faccio una domanda e tu me ne dai indietro una usata."), (D, 15.42, 17.95, "T", "Se mi dici chi, ti rispondo."), (D, 18.34, 19.75, "N", "L'acqua calda."), (D, 20.62, 21.90, "T", "È andata via."), (D, 22.92, 27.35, "N", "Bastavano due battute. Ne abbiamo fatte otto."), (D, 28.02, 30.45, "T", "Fuori ci sono quattordici gradi."), (D, 30.66, 32.80, "T", "E c'è un asciugamano solo."), (D, 33.60, 34.55, "N", "Lo so."), (D, 35.22, 37.85, "T", "E chi resta è un santo."), (D, 39.30, 41.00, "T", "Potremmo uscire insieme."),
 (E, 1.00, 1.92, "T", "Sono io?"), (E, 3.00, 4.68, "N", "È una cosa di marzo."), (E, 5.86, 7.28, "T", "E cos'è successo?"), (E, 8.32, 9.80, "N", "Ci siamo lasciati."), (E, 11.85, 12.68, "N", "Noi."), (E, 14.69, 15.84, "T", "E io c'ero?"), (E, 16.99, 19.88, "N", "Ti ho scritto: «È finita»."), (E, 21.43, 22.82, "T", "Era la lavatrice."), (E, 23.24, 25.28, "N", "Come, la lavatrice?"), (E, 26.02, 33.10, "T", "Era partita. Mi scrivi: «È finita». Ti ho risposto: «Ci penso io»."), (E, 34.42, 38.80, "N", "Ho pianto tre giorni, per quel «Ci penso io»."), (E, 39.95, 41.28, "T", "E io ho steso."), (E, 42.50, 50.02, "N", "Sono tornata a prendere le mie cose, ed erano tutte stese. I calzini a coppie."), (E, 50.97, 52.25, "T", "Erano bagnati."), (E, 53.88, 58.78, "N", "Ho pensato: quest'uomo mi sta chiedendo di restare."), (E, 60.81, 63.64, "T", "No, io stavo solo…"), (E, 64.78, 65.55, "T", "Sì."), (E, 67.04, 68.38, "N", "Sì cosa?"), (E, 70.69, 73.76, "T", "Adesso che me lo spieghi, sì."),
 (F, 3.14, 5.40, "T", "Ha smesso di piovere, di sotto?"), (F, 5.45, 7.92, "N", "Secondo me ha ringraziato."), (F, 8.16, 11.22, "N", "Teo. Cosa c'è scritto dietro di te?"), (F, 11.29, 14.66, "T", "Ah. Sì. L'ho scritto stamattina."), (F, 14.89, 16.24, "N", "Stamattina."), (F, 16.73, 18.38, "T", "Non sapevo come dirtelo."), (F, 18.49, 20.40, "N", "Potevi mandarmi un messaggio."), (F, 20.59, 22.68, "T", "I messaggi li capiamo a modo nostro."), (F, 22.94, 24.32, "N", "E da quando lo sai?"), (F, 24.55, 28.24, "T", "Da ieri. Ma ce n'era ancora un dito. Me l'hai tirato in testa."), (F, 28.26, 29.10, "N", "Compralo."), (F, 29.20, 30.24, "T", "Ci penso io."), (F, 32.93, 36.20, "N", "Vedi? Basta metterci il soggetto."), (F, 36.40, 37.60, "N", "A cosa pensi?"), (F, 38.05, 38.90, "T", "A niente."), (F, 39.42, 40.72, "N", "Anch'io ti amo."), (F, 43.46, 44.70, "N", "Non rispondere.")]
def pronta(x, who, it, J):
    """One line, trimmed, levelled, written."""
    P = phrases(x, .5, .04); x = x[int(P[0][0] * SR):int(P[-1][1] * SR)] if P else x; pause = .34; q_ = phrases(x, .12, 0.); ex = sum(max(0, v[0] - u[1] - pause) for u, v in zip(q_, q_[1:])); x = tighten(x, len(x) / SR - ex) if ex > .05 else x.copy()
    h = int(.012 * SR); x[:h] *= np.linspace(0, 1, h); x[-4 * h:] *= np.linspace(1, 0, 4 * h); e = np.sqrt(np.convolve(x ** 2, np.ones(1200) / 1200, "same")); x = np.tanh(x * (.125 if who == "N" else .13) / np.percentile(e, 90)); e = np.sqrt(np.convolve(x ** 2, np.ones(1440) / 1440, "same"))[::480]; k = chiave({"N": "NINA", "T": "TEO", "V": "VOCE"}[who], it)
    sf.write(VOCI / f"{k}.wav", x, SR, subtype="PCM_16"); J[k] = dict(dur=round(len(x) / SR, 3), env=[round(float(v / (e.max() + 1e-9)), 3) for v in e])
def scegli():
    """Of the takes made at home keeps, line by line, the one with the right words, the right voice and a living melody."""
    from difflib import SequenceMatcher; from dialogue import norm; from chi import xv, N_V, T_V; J = json.loads((VOCI / "voci.json").read_text()); bad = []
    for who, it, _ in json.loads((VOCI / "casa.json").read_text()):
        k = chiave(who, it); B = []
        for p in sorted((VOCI / "prove").glob(k + "_?.wav")):
            x = load(p); txt = norm(" ".join(w for w, _ in words(x))); m = SequenceMatcher(None, txt.replace(" ", ""), norm(it).replace(" ", "")).ratio(); v = xv(x); sim = float(v @ (N_V if who == "NINA" else T_V)); f = f0(x); d = len(x) / SR; want = .35 + .062 * len(it); B.append((m * 2 + sim + min(.3, f.std() / 200) - .5 * abs(np.log(d / want)), m, sim, d, p.name, txt, x))
        if not B: bad.append(k); continue
        b = max(B, key=lambda q: q[0]); print(f"{b[1]:.2f} {b[2]:.2f} {b[3]:5.2f}s {b[4][:44]:44s} {b[5][:60]}", "   <<<<" if b[1] < .9 else ""); (bad.append(k) if b[1] < .9 else None); x = b[6]; who = "VOCE" if it.startswith("Andrea! Per") else who; from scipy.signal import resample_poly; pronta(resample_poly(x, 100, 84).astype(np.float32) if who == "VOCE" else x, who[0], it, J)
    (VOCI / "voci.json").write_text(json.dumps(J)); print("da rifare:", bad)
def taglia():
    X = {}; J = json.loads((VOCI / "voci.json").read_text()) if (VOCI / "voci.json").exists() else {}
    for f, a, b, who, it in TAKES:
        if f not in X: X[f] = load(VOCI / "grezze" / f"{f}.wav")
        pronta(X[f][int(a * SR):int(b * SR)].copy(), who, it, J)
    x = load(VOCI / "grezze" / "finale.wav")[int(.02 * SR):int(3.12 * SR)]; x[-4000:] *= np.linspace(1, 0, 4000); sf.write(VOCI / "RISO.wav", x * .13 / np.percentile(np.abs(x), 97), SR, subtype="PCM_16")
    (VOCI / "voci.json").write_text(json.dumps(J))
    miss = sorted({l["id"] for l in LINES} - set(J)); print(len(J), "battute pronte, mancano", len(miss)); return miss
if __name__ == "__main__": scegli() if A0 == ["scegli"] else taglia()
