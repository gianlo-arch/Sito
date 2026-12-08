import math
import os
import subprocess
import wave
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# --- CONFIGURAZIONE ---
WIDTH, HEIGHT = 1280, 720
BAR_H = 95  # Bande nere per formato 2.35:1 alla Sergio Leone
FPS = 24
DURATION = 60
TOTAL_FRAMES = FPS * DURATION
SAMPLE_RATE = 44100

VIDEO_TEMP = "temp_video.mp4"
AUDIO_TEMP = "temp_audio.wav"
OUTPUT_FINAL = "duello_leone_manga.mp4"


def get_font(size):
    """Carica un font di sistema disponibile, con fallback sicuro."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Impact.ttf",
        "C:\\Windows\\Fonts\\impact.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


# --- GENERAZIONE AUDIO PROCEDURALE ---
def generate_audio(filename):
    print("Sintesi colonna sonora in corso...")
    t = np.linspace(0, DURATION, SAMPLE_RATE * DURATION, endpoint=False)
    audio = np.zeros_like(t)

    # 1. Vento del deserto
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 1, len(t))
    kernel = np.ones(150) / 150
    wind = np.convolve(noise, kernel, mode="same")
    wind_env = 0.15 + 0.10 * np.sin(2 * np.pi * 0.12 * t)
    audio += wind * wind_env * 1.8

    # 2. Motivo minimalista ispirato a Morricone (fischio/armonico in Re minore)
    notes = [
        (6.0, 2.0, 587.33),   # D5
        (8.5, 1.5, 698.46),   # F5
        (10.5, 2.5, 523.25),  # C5
        (16.0, 2.0, 587.33),  # D5
        (18.5, 1.5, 659.25),  # E5
        (20.5, 3.0, 440.00),  # A4
        (27.0, 2.5, 587.33),  # D5
        (30.0, 3.0, 440.00),  # A4
    ]
    for start, dur, freq in notes:
        mask = (t >= start) & (t < start + dur)
        nt = t[mask] - start
        vibrato = 1.0 + 0.008 * np.sin(2 * np.pi * 5.5 * nt)
        env = np.sin(np.pi * nt / dur) ** 0.6
        audio[mask] += 0.18 * env * np.sin(2 * np.pi * freq * vibrato * nt)

    # 3. Battito cardiaco accelerato (35s -> 49.5s)
    beat_time = 35.0
    interval = 0.85
    while beat_time < 49.5:
        for offset, amp in [(0.0, 0.55), (0.16, 0.35)]:
            bt = beat_time + offset
            mask = (t >= bt) & (t < bt + 0.14)
            lt = t[mask] - bt
            freq_sweep = 75 * np.exp(-15 * lt) + 35
            env = np.exp(-25 * lt)
            audio[mask] += amp * env * np.sin(2 * np.pi * freq_sweep * lt)
        beat_time += interval
        interval = max(0.24, interval * 0.90)

    # 4. Sparo al secondo 50.0
    shot_start = 50.0
    mask = (t >= shot_start) & (t < shot_start + 2.5)
    st = t[mask] - shot_start
    bang = rng.normal(0, 1, len(st)) * np.exp(-7.0 * st)
    boom = np.sin(2 * np.pi * 55 * np.exp(-2 * st) * st) * np.exp(-3.5 * st)
    audio[mask] += 0.95 * bang + 0.6 * boom

    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(filename, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


# --- EFFETTI MANGA E PELLICOLA 35MM ---
def add_screentone(img_arr, density=6):
    """Applica un retino manga sui mezzitoni."""
    h, w = img_arr.shape
    y, x = np.ogrid[:h, :w]
    dots = (x % density == 0) & (y % density == 0)
    midtones = (img_arr > 70) & (img_arr < 190)
    out = img_arr.copy()
    out[midtones & dots] = 30
    return out


def draw_speed_lines(draw, cx, cy, intensity=60, inner_r=220, seed=0):
    """Disegna le linee cinetiche radiali (shuchusen)."""
    rng = np.random.default_rng(seed)
    for _ in range(intensity):
        angle = rng.uniform(0, 2 * math.pi)
        r1 = inner_r + rng.uniform(-30, 80)
        r2 = 900
        x1, y1 = cx + math.cos(angle) * r1, cy + math.sin(angle) * r1
        x2, y2 = cx + math.cos(angle) * r2, cy + math.sin(angle) * r2
        w = int(rng.choice([1, 2, 3, 5]))
        draw.line([(x1, y1), (x2, y2)], fill=0, width=w)


def apply_letterbox(draw):
    """Aggiunge le bande nere cinematografiche 2.35:1."""
    draw.rectangle([0, 0, WIDTH, BAR_H], fill=0)
    draw.rectangle([0, HEIGHT - BAR_H, WIDTH, HEIGHT], fill=0)


class FilmFX:
    """Simulazione procedurale di pellicola 35mm: grana, vignettatura, graffi e flicker."""

    def __init__(self, width, height, bar_h):
        self.w = width
        self.h = height
        self.bar_h = bar_h
        self.vignette_mask = self._build_vignette()
        self.active_scratches = []

    def _build_vignette(self):
        y, x = np.ogrid[:self.h, :self.w]
        cx, cy = self.w / 2.0, self.h / 2.0
        rx = self.w * 0.58
        ry = (self.h - 2 * self.bar_h) * 0.65
        dist = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
        mask = np.clip(1.0 - 0.55 * (dist ** 2.2), 0.35, 1.0)
        return mask.astype(np.float32)

    def _update_scratches(self, rng):
        next_scratches = []
        for s in self.active_scratches:
            s["life"] -= 1
            if s["life"] > 0:
                s["x"] = int(np.clip(s["x"] + rng.integers(-2, 3), 0, self.w - 1))
                next_scratches.append(s)
        self.active_scratches = next_scratches

        if rng.random() < 0.14 and len(self.active_scratches) < 4:
            self.active_scratches.append({
                "x": int(rng.integers(40, self.w - 40)),
                "life": int(rng.integers(6, 28)),
                "width": int(rng.choice([1, 1, 2])),
                "bright": bool(rng.random() < 0.6),
                "alpha": float(rng.uniform(0.25, 0.65)),
            })

    def apply(self, arr, frame_idx):
        rng = np.random.default_rng(frame_idx * 997 + 13)
        frame = arr.astype(np.float32)

        # 1. Flicker di proiezione
        frame *= 1.0 + rng.normal(0.0, 0.022)

        # 2. Grana 35mm organica modulata sui mezzitoni
        grain_small = rng.normal(0.0, 1.0, (self.h // 2, self.w // 2)).astype(np.float32)
        grain = cv2.resize(grain_small, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        midtone_weight = 1.0 - np.abs((frame / 127.5) - 1.0)
        frame += grain * (14.0 + 18.0 * midtone_weight)

        # 3. Vignettatura anamorfica
        frame *= self.vignette_mask

        # 4. Graffi verticali persistenti
        self._update_scratches(rng)
        for s in self.active_scratches:
            x0 = s["x"]
            x1 = min(self.w, x0 + s["width"])
            target_val = 245.0 if s["bright"] else 15.0
            a = s["alpha"]
            frame[self.bar_h:self.h - self.bar_h, x0:x1] = (
                frame[self.bar_h:self.h - self.bar_h, x0:x1] * (1.0 - a) + target_val * a
            )

        out = np.clip(frame, 0, 255).astype(np.uint8)

        # 5. Polvere e granelli su singolo fotogramma
        num_specks = int(rng.integers(2, 9))
        for _ in range(num_specks):
            sx = int(rng.integers(10, self.w - 10))
            sy = int(rng.integers(self.bar_h + 10, self.h - self.bar_h - 10))
            r = int(rng.choice([1, 2, 3]))
            val = 250 if rng.random() < 0.4 else 10
            cv2.circle(out, (sx, sy), r, val, -1)

        return out


# --- SCENE DEL CORTOMETRAGGIO ---
def draw_wide_shot(draw, t, fallen=False):
    draw.rectangle([0, BAR_H, WIDTH, 440], fill=235)
    draw.rectangle([0, 440, WIDTH, HEIGHT - BAR_H], fill=170)
    draw.line([(0, 440), (WIDTH, 440)], fill=0, width=4)

    draw.ellipse([580, 140, 700, 260], fill=255, outline=0, width=5)

    draw.polygon([(0, 440), (180, 340), (380, 440)], fill=100, outline=0)
    draw.polygon([(850, 440), (1050, 320), (1280, 440)], fill=90, outline=0)

    # Pistolero A
    ax, ay = 260, 460
    draw.polygon([(ax - 25, ay), (ax + 25, ay), (ax + 15, ay - 95), (ax - 15, ay - 95)], fill=0)
    draw.ellipse([ax - 14, ay - 122, ax + 14, ay - 94], fill=0)
    draw.rectangle([ax - 32, ay - 118, ax + 32, ay - 112], fill=0)

    # Pistolero B
    bx, by = 1020, 460
    if not fallen:
        draw.polygon([(bx - 25, by), (bx + 25, by), (bx + 15, by - 95), (bx - 15, by - 95)], fill=0)
        draw.ellipse([bx - 14, by - 122, bx + 14, by - 94], fill=0)
        draw.rectangle([bx - 30, by - 118, bx + 30, by - 112], fill=0)
    else:
        draw.polygon([(bx - 45, by + 10), (bx + 45, by + 10), (bx + 20, by - 25), (bx - 20, by - 20)], fill=0)

    rng = np.random.default_rng(int(t * 10))
    for _ in range(35):
        px = int((rng.uniform(0, WIDTH) + t * 240) % WIDTH)
        py = int(rng.uniform(360, HEIGHT - BAR_H))
        draw.line([(px, py), (px + 28, py - 3)], fill=40, width=2)


def draw_eyes_closeup(draw, t, variant="A", intense=False):
    draw.rectangle([0, BAR_H, WIDTH, HEIGHT - BAR_H], fill=215)
    draw.polygon([(0, BAR_H), (WIDTH, BAR_H), (WIDTH, 250), (0, 290)], fill=15)

    draw.polygon([(180, 290), (540, 345), (530, 368), (170, 320)], fill=0)
    draw.polygon([(1100, 290), (740, 345), (750, 368), (1110, 320)], fill=0)

    for cx in [370, 910]:
        draw.polygon([(cx - 140, 385), (cx, 355), (cx + 140, 385), (cx, 415)], fill=255, outline=0, width=6)
        jitter = int(math.sin(t * 25) * 3) if intense else 0
        draw.ellipse([cx - 22 + jitter, 365, cx + 22 + jitter, 405], fill=0)
        draw.ellipse([cx - 8 + jitter, 372, cx + 2 + jitter, 382], fill=255)

    if variant == "A":
        for i in range(6):
            sx = 1080 + int(math.sin(t * 3 + i) * 18)
            sy = 620 - i * 65 - int((t * 40) % 65)
            draw.ellipse([sx - 25, sy - 25, sx + 25, sy + 25], outline=80, width=3)
    else:
        drop_y = 280 + int(((t - 25) * 28) % 240)
        draw.polygon([(150, drop_y - 25), (136, drop_y + 10), (164, drop_y + 10)], fill=255, outline=0)
        draw.ellipse([136, drop_y, 164, drop_y + 26], fill=255, outline=0, width=3)

    if intense:
        draw_speed_lines(draw, WIDTH // 2, HEIGHT // 2, intensity=80, inner_r=300, seed=int(t * 24))


def draw_hand_holster(draw, t, intense=False):
    draw.rectangle([0, BAR_H, WIDTH, HEIGHT - BAR_H], fill=200)
    draw.rectangle([0, 240, WIDTH, 330], fill=30)
    draw.polygon([(480, 330), (740, 330), (690, 620), (520, 620)], fill=15, outline=0)
    draw.polygon([(540, 230), (660, 230), (690, 360), (560, 360)], fill=90, outline=0, width=5)

    twitch = int(math.sin(t * 35) * 6) if intense else int(math.sin(t * 8) * 3)
    hx, hy = 460 + twitch, 430
    draw.ellipse([hx - 70, hy - 50, hx + 80, hy + 50], fill=240, outline=0, width=6)
    for i in range(4):
        fy = hy - 35 + i * 24
        draw.line([(hx + 65, fy), (hx + 150, fy + 10)], fill=0, width=8)

    if intense:
        draw_speed_lines(draw, 600, 380, intensity=90, inner_r=220, seed=int(t * 24))


def render_video():
    print(f"Rendering di {TOTAL_FRAMES} fotogrammi ({DURATION}s a {FPS} fps)...")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(VIDEO_TEMP, fourcc, FPS, (WIDTH, HEIGHT))
    film_fx = FilmFX(WIDTH, HEIGHT, BAR_H)

    font_big = get_font(96)
    font_med = get_font(54)
    font_sfx = get_font(120)

    for f in range(TOTAL_FRAMES):
        t = f / FPS
        img = Image.new("L", (WIDTH, HEIGHT), 255)
        draw = ImageDraw.Draw(img)

        if t < 5.0:
            draw.rectangle([0, 0, WIDTH, HEIGHT], fill=0)
            draw.text((WIDTH // 2, HEIGHT // 2 - 40), "IL DUELLO DEL VENTO", fill=255, font=font_big, anchor="mm")
            draw.text((WIDTH // 2, HEIGHT // 2 + 55), "OMAGGIO A SERGIO LEONE & MANGA", fill=160, font=font_med, anchor="mm")

        elif t < 15.0:
            draw_wide_shot(draw, t, fallen=False)
            if t > 11.0:
                draw.text((120, 160), "VOOOOSH...", fill=0, font=font_med)

        elif t < 25.0:
            draw_eyes_closeup(draw, t, variant="A", intense=False)
            draw.text((80, 520), "DOOM...", fill=0, font=font_med)

        elif t < 35.0:
            draw_eyes_closeup(draw, t, variant="B", intense=False)
            draw.text((950, 520), "GOGOGO...", fill=0, font=font_med)

        elif t < 43.0:
            draw_hand_holster(draw, t, intense=False)

        elif t < 50.0:
            cut_speed = 0.7 if t < 46.5 else 0.35
            shot_idx = int((t - 43.0) / cut_speed) % 3
            if shot_idx == 0:
                draw_eyes_closeup(draw, t, variant="A", intense=True)
            elif shot_idx == 1:
                draw_eyes_closeup(draw, t, variant="B", intense=True)
            else:
                draw_hand_holster(draw, t, intense=True)

        elif t < 53.0:
            if t < 50.25:
                draw.rectangle([0, 0, WIDTH, HEIGHT], fill=255)
            else:
                draw.rectangle([0, BAR_H, WIDTH, HEIGHT - BAR_H], fill=255)
                draw_speed_lines(draw, WIDTH // 2, HEIGHT // 2, intensity=140, inner_r=140, seed=f)
                draw.text((WIDTH // 2, HEIGHT // 2), "BANG!!", fill=0, font=font_sfx, anchor="mm")

        elif t < 57.5:
            draw_wide_shot(draw, t, fallen=True)

        else:
            draw.rectangle([0, 0, WIDTH, HEIGHT], fill=0)
            draw.text((WIDTH // 2, HEIGHT // 2), "FINE", fill=255, font=font_big, anchor="mm")

        arr = np.array(img)
        if 5.0 <= t < 57.5 and not (50.0 <= t < 50.25):
            arr = add_screentone(arr)
            arr = film_fx.apply(arr, f)
            img = Image.fromarray(arr)
            draw = ImageDraw.Draw(img)
            apply_letterbox(draw)
            arr = np.array(img)
        elif not (50.0 <= t < 50.25):
            arr = film_fx.apply(arr, f)

        frame_bgr = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
        writer.write(frame_bgr)

    writer.release()
    print("Rendering video completato.")


def mux_audio_video():
    print("Unione di video e audio con ffmpeg...")
    cmd_h264 = [
        "ffmpeg", "-y",
        "-i", VIDEO_TEMP,
        "-i", AUDIO_TEMP,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-shortest",
        OUTPUT_FINAL,
    ]
    cmd_copy = [
        "ffmpeg", "-y",
        "-i", VIDEO_TEMP,
        "-i", AUDIO_TEMP,
        "-c:v", "copy",
        "-c:a", "aac",
        "-shortest",
        OUTPUT_FINAL,
    ]
    try:
        subprocess.run(cmd_h264, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        subprocess.run(cmd_copy, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print("ffmpeg non trovato nel sistema.")
        print(f"File separati pronti: {VIDEO_TEMP} e {AUDIO_TEMP}")
        return

    os.remove(VIDEO_TEMP)
    os.remove(AUDIO_TEMP)
    print(f"Fatto! Cortometraggio salvato in: {OUTPUT_FINAL}")


if __name__ == "__main__":
    generate_audio(AUDIO_TEMP)
    render_video()
    mux_audio_video()
