"""Make one MindSketch stickman Short and put it in the Drive Queue folder.

python3 make_daily.py                         full run (needs GEMINI_API_KEY or ANTHROPIC_API_KEY + Google secrets)
python3 make_daily.py --script s.json --no-upload   offline test with a ready script
Env: DRIVE_QUEUE_FOLDER_ID, DRIVE_PUBLISHED_FOLDER_ID, VOICES_DIR (default voices/), BUILD_DIR (default build/)
"""
import argparse, datetime, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def run(*args):
    print("+", " ".join(args), flush=True)
    subprocess.run(args, check=True, cwd=HERE)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration",
                          "-show_entries", "format=duration", "-of", "json", path], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def check_video(path, vo_seconds):
    info = probe(path)
    streams = info["streams"]; dur = float(info["format"]["duration"])
    v = [s for s in streams if s["codec_type"] == "video"]; a = [s for s in streams if s["codec_type"] == "audio"]
    problems = []
    if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920): problems.append("video is not 1080x1920")
    if not a: problems.append("no audio stream")
    if not (25 <= dur <= 75): problems.append(f"duration {dur:.1f}s is outside 25-75s")
    if abs(dur - vo_seconds) > 0.6: problems.append(f"duration {dur:.1f}s does not match voiceover {vo_seconds:.1f}s")
    if os.path.getsize(path) < 300_000: problems.append("file is suspiciously small")
    return dur, problems


def safe_name(title):
    keep = "".join(c for c in title if c.isalnum() or c in " '-,?!").strip()
    return f"{keep} #shorts.mp4"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script"); ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--topic", help="force a topic id")
    a = ap.parse_args()

    build = os.environ.get("BUILD_DIR", os.path.join(HERE, "build")); os.makedirs(build, exist_ok=True)
    voices = os.environ.get("VOICES_DIR", os.path.join(HERE, "voices"))
    topics = json.load(open(os.path.join(HERE, "topics.json")))["topics"]
    log_path = os.path.join(HERE, "used_topics.json"); log = json.load(open(log_path))
    used = {u["id"] for u in log["used"]}
    queue_id = os.environ.get("DRIVE_QUEUE_FOLDER_ID", "1Vbk8tyYVgoYyZDIbXdIllpZU2pducPP7")
    published_id = os.environ.get("DRIVE_PUBLISHED_FOLDER_ID", "14r5oeekOKaaaCahDcdNhCHuZpCa4DpmZ")

    svc = None; existing = []
    if not a.no_upload:
        import drive_io
        svc = drive_io.drive(); existing = drive_io.list_titles(svc, [queue_id, published_id])
        print(f"{len(existing)} videos already in Queue/Published")

    if a.script:
        script = json.load(open(a.script)); topic_id = script.get("topic_id", "manual")
        match = [t for t in topics if t["id"] == topic_id]
        if match:
            from write_script import validate
            script = validate(script, match[0])
    else:
        from write_script import write_script
        pool = [t for t in topics if (a.topic and t["id"] == a.topic) or (not a.topic and t["id"] not in used)]
        if not pool: sys.exit("All topics are used. Add more to topics.json.")
        script = None
        for t in pool:
            script = write_script(t, existing)
            if script: break
            print(f"skip {t['id']}: already covered on the channel")
            log["used"].append({"id": t["id"], "date": str(datetime.date.today()), "skipped": "already covered"})
        if not script: sys.exit("No topic left that the channel hasn't covered.")
        topic_id = script["topic_id"]

    sp = os.path.join(build, "script.json"); json.dump(script, open(sp, "w"), indent=1)
    run(PY, "tts.py", sp, voices, build)
    tl = os.path.join(build, "timeline.json"); vo_sec = json.load(open(tl))["duration"]
    run(PY, "render.py", sp, tl, os.path.join(build, "video.mp4"))
    run(PY, "sound.py", sp, tl, os.path.join(build, "vo.wav"), os.path.join(build, "mix.wav"))
    final = os.path.join(build, "final.mp4")
    run("ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(build, "video.mp4"), "-i", os.path.join(build, "mix.wav"),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", final)
    dur, problems = check_video(final, vo_sec)
    print(f"final.mp4 {dur:.1f}s", "OK" if not problems else problems)
    if problems: sys.exit("Video failed its checks, nothing uploaded: " + "; ".join(problems))

    name = safe_name(script["title"])
    entry = {"id": topic_id, "date": str(datetime.date.today()), "title": script["title"], "file": name}
    if svc:
        entry["drive_file_id"] = drive_io.upload(svc, final, name, queue_id)
        print("uploaded to Queue:", name)
    else:
        print("not uploaded (--no-upload):", name)
    if not a.script or svc:
        log["used"].append(entry); json.dump(log, open(log_path, "w"), indent=1)
    json.dump(entry, open(os.path.join(build, "result.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
