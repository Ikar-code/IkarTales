"""Pipeline de démonstration : script -> voix -> images -> vidéo MP4 (livre audio illustré).

Étapes : 1. voix (Edge TTS)  2. images (Cloudflare FLUX)  3. montage (FFmpeg : zoom lent, sous-titres).
Les prompts d'images sont construits automatiquement : style fixe + scène + fiche de chaque personnage présent.

Variables : CF_ACCOUNT_ID, CF_API_TOKEN (images), STEPS (défaut 4), FAKE=1 (essai local sans réseau).
Sortie : out/demo/video.mp4, out/demo/rapport.json
"""
import asyncio, base64, json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

RACINE = Path(__file__).parent
SORTIE = Path("out/demo")
FPS, L, H = 25, 1920, 1080
MODEL = "@cf/black-forest-labs/flux-1-schnell"
FAKE = os.environ.get("FAKE") == "1"


def prompt_image(style, fiches, scene):
    persos = [fiches[n] for n in scene["persos"]]
    return f"{style}. " + " ".join(persos + [f"Scene: {scene['scene']}."])


def duree(chemin):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(chemin)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def voix(texte, voice, sortie):
    if FAKE:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency=220:duration={max(3, len(texte) / 14):.1f}", str(sortie)], check=True)
        return
    import edge_tts
    asyncio.run(edge_tts.Communicate(texte, voice).save(str(sortie)))


def image(prompt, sortie):
    if FAKE:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (1024, 1024), (30, 60, 50)); d = ImageDraw.Draw(im)
        d.text((40, 40), prompt[-200:], fill=(255, 255, 255)); im.save(sortie); return
    url = f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}/ai/run/{MODEL}"
    req = urllib.request.Request(url, json.dumps({"prompt": prompt, "steps": int(os.environ.get("STEPS", "4"))}).encode(),
                                 {"Authorization": f"Bearer {os.environ['CF_API_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        sortie.write_bytes(base64.b64decode(json.loads(r.read())["result"]["image"]))


def cadre_16_9(src, dst):
    """Image carrée au centre, fond flou de la même image : remplit le 16:9 sans déformer."""
    from PIL import Image, ImageFilter
    im = Image.open(src).convert("RGB")
    fond = im.resize((L, L)).crop((0, (L - H) // 2, L, (L - H) // 2 + H)).filter(ImageFilter.GaussianBlur(40))
    fond.paste(im.resize((H, H)), ((L - H) // 2, 0))
    fond.save(dst, quality=95)


def srt_temps(s):
    h, m, sec = int(s // 3600), int(s % 3600 // 60), s % 60
    return f"{h:02d}:{m:02d}:{sec:06.3f}".replace(".", ",")


def sous_titres(texte, debut, d):
    """Une ligne de sous-titre par phrase, durée proportionnelle au nombre de caractères."""
    phrases = [p.strip() for p in re.split(r"(?<=[.!?])\s+", texte) if p.strip()]
    total, t, blocs = sum(len(p) for p in phrases), debut, []
    for p in phrases:
        fin = t + d * len(p) / total
        blocs.append((t, fin, p)); t = fin
    return blocs


def main():
    script = json.loads((RACINE / "demo_script.json").read_text(encoding="utf-8"))
    cfg = json.loads((RACINE / "personnages.json").read_text(encoding="utf-8"))
    if not FAKE and not (os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN")):
        print("CF_ACCOUNT_ID et CF_API_TOKEN requis (ou FAKE=1)."); return 2
    SORTIE.mkdir(parents=True, exist_ok=True)
    rapport, clips, srt, cumul, t0 = {"scenes": []}, [], [], 0.0, time.time()
    for i, sc in enumerate(script["scenes"], 1):
        t = time.time()
        mp3, png, cadre, clip = (SORTIE / f"s{i:02d}.{e}" for e in ("mp3", "png", "cadre.jpg", "mp4"))
        voix(sc["texte"], script["voix"], mp3); d = duree(mp3) + 0.4
        p = prompt_image(cfg["style"], cfg["personnages"], sc); image(p, png); cadre_16_9(png, cadre)
        n = int(d * FPS); sens = "min(zoom+0.0006,1.12)" if i % 2 else "if(eq(on,1),1.12,max(zoom-0.0006,1.0))"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(cadre), "-i", str(mp3), "-filter_complex",
                        f"[0:v]zoompan=z='{sens}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={L}x{H}:fps={FPS},format=yuv420p[v];"
                        f"[1:a]apad=pad_dur=0.4[a]", "-map", "[v]", "-map", "[a]", "-t", f"{d:.2f}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", str(clip)], check=True)
        clips.append(clip); srt += sous_titres(sc["texte"], cumul, d - 0.4); cumul += d
        rapport["scenes"].append({"n": i, "secondes": round(d, 1), "prompt": p, "temps_calcul_s": round(time.time() - t, 1)})
        print(f"scène {i}/{len(script['scenes'])} OK ({d:.1f} s d'audio)")
    liste = SORTIE / "liste.txt"; liste.write_text("".join(f"file '{c.name}'\n" for c in clips))
    brut = SORTIE / "brut.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(liste), "-c", "copy", str(brut)], check=True)
    (SORTIE / "sous-titres.srt").write_text("".join(f"{k}\n{srt_temps(a)} --> {srt_temps(b)}\n{txt}\n\n" for k, (a, b, txt) in enumerate(srt, 1)), encoding="utf-8")
    style = "FontName=DejaVu Sans,FontSize=11,Bold=1,Outline=2,Shadow=1,MarginV=40,Alignment=2"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "brut.mp4", "-vf", f"subtitles=sous-titres.srt:force_style='{style}'",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", "video.mp4"], check=True, cwd=SORTIE)
    rapport.update(duree_video_s=round(cumul, 1), temps_total_s=round(time.time() - t0, 1), mode="fake" if FAKE else "reel")
    (SORTIE / "rapport.json").write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Vidéo : {cumul:.0f} s, calcul {rapport['temps_total_s']} s -> {SORTIE / 'video.mp4'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
