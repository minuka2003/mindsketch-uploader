# MindSketch daily stickman pipeline

Once a day, GitHub Actions (free) picks the next topic, has a model write the script, makes a free Kokoro voiceover, draws the stickman animation, mixes sound and music, checks the file, and drops `Title #shorts.mp4` into your Google Drive **Queue** folder. Your existing Zap "MindSketch Drive Queue → Facebook Page Video" posts every new file in that folder to the MindSketch Page, so nothing changes on the Zapier side.

```
topics.json ──> write_script.py (Gemini free, or Claude) ──> tts.py (Kokoro) ──> render.py (cairo) ──> sound.py ──> ffmpeg
                                                                                                     │
                       used_topics.json <── log ── make_daily.py ── checks ── upload to Drive Queue ─┘ ──> your Zap ──> Facebook
```

## What it costs
- GitHub Actions: free in a public repo (about 6-8 minutes a run). In a private repo it uses roughly 240 of the 2,000 free minutes a month.
- Voice, animation, sound: free, all run on the GitHub machine.
- Script writing: **Gemini** (default) has a free tier in Google AI Studio; one call a day. On the free tier Google may use the prompts to improve its products. **Claude** is the paid option (`SCRIPT_MODEL_PROVIDER=claude`, Claude Opus 5.5 by default): roughly a few US cents a day at current API prices.

## Files
| File | What it does |
|---|---|
| `make_daily.py` | Runs the whole day: topic → script → voice → video → checks → Drive upload → log |
| `write_script.py` | Prompt + strict checks. Rejects any number that isn't in the topic's fact, and skips a topic if the model says your channel already covered it |
| `render.py`, `draw.py` | Scene library (hook, story, two, crowd, turn, title, stat, think, payoff, end) so any topic renders without new code |
| `tts.py`, `sound.py` | Kokoro voiceover with word timings; whooshes, pops, ding, music bed ducked under the voice |
| `drive_io.py` | Reads titles already in Queue/Published, uploads the new MP4 |
| `topics.json` | 34 topics with one fact each. None repeats the 17 videos already in your Queue folder |
| `used_topics.json` | Log of what has run, so a topic never runs twice |
| `.github/workflows/daily_stickman.yml` | The daily schedule |
| `samples/` | A test script and a contact sheet of the rendered test video |

## Setup (about 20 minutes)

### 1. Files in GitHub
This folder lives in the `mindsketch-uploader` repo as `stickman-daily/`, with the schedule in `.github/workflows/daily_stickman.yml`. It reuses the Google secrets the repo already has. Scheduled jobs only run from the default branch, so nothing runs until this is merged.

### 2. Fix the Google sign-in first
Your current YouTube uploader in that repo has failed every day since 26 November, and this pipeline uses the same three secrets. A common cause: an OAuth app left in **Testing** mode gives refresh tokens that stop working after 7 days.
1. Google Cloud Console → APIs & Services → OAuth consent screen → **Publish app** (to "In production"). For your own account you can click through the "unverified app" warning.
2. Run `python get_refresh_token.py client_secret.json` again (it's in the repo) and paste the new `GOOGLE_REFRESH_TOKEN` into the repo secret.
The token needs the full Drive scope (the existing script asks for it), so the job can read your Queue titles and upload.

### 3. Add the secrets
Repo → Settings → Secrets and variables → Actions:
| Secret | Where from |
|---|---|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REFRESH_TOKEN` | Already there; refresh the token as in step 2 |
| `GEMINI_API_KEY` | Google AI Studio → Get API key (free tier) |
| `ANTHROPIC_API_KEY` | Only if you want Claude; then also add a repository **variable** `SCRIPT_MODEL_PROVIDER` = `claude` |

Optional variable `GEMINI_MODEL` if Google renames the free model (default `gemini-3.8-flash`).

### 4. Zapier
Nothing to change. The Zap watches folder `YouTube Shorts Automation/Queue` and is on. It uses the file name as the Facebook title and strips `.mp4` and `#shorts`, which is why the pipeline names files `Title #shorts.mp4`.

### 5. Test, then let it run
Actions tab → **Daily MindSketch stickman video** → Run workflow. Watch the run, download the `stickman-…` artifact to see the video, and check the Facebook Page a few minutes later. After that it runs by itself every day at **8:00 AM Sri Lanka time** (02:30 UTC). GitHub can start scheduled jobs late by a few minutes, sometimes more.

## Not overlapping with Gemini
- Posting time: Gemini's videos have been landing in the Queue around 4:30-5 PM and 10:30 PM-2 AM Sri Lanka time, so 8 AM keeps the Page spaced out.
- Topics: `topics.json` already leaves out what's in the Queue (bystander, halo, mere exposure, framing, survivorship, Dunning-Kruger, planning, Pygmalion, Ben Franklin, pratfall, choice overload, sunk cost, Diderot, IKEA, Zeigarnik, spotlight, Baader-Meinhof). Each day the job also sends the model the titles in Queue and Published, and the model skips a topic it sees there.
- Best fix: give Gemini the same `topics.json` / `used_topics.json`, or tell it to avoid the list, so both draw from one plan.

## Things to know
- The YouTube uploader in the same repo (if it starts working again) takes the oldest video from Queue every day and posts it to YouTube, so these videos would go to YouTube too, after everything older in the Queue (Gemini adds two a day, so that wait keeps growing).
- Facts in `topics.json` come from well-known published studies but were written from memory; read each fact before relying on it. The script can't add numbers beyond them.
- Each video is checked (1080×1920, audio present, 25-75 s, length matches the voice). If a check fails, nothing is uploaded and the run shows as failed.
- To add topics, append entries to `topics.json` in the same shape.

## Run it on your own computer
```
pip install -r requirements.txt     # plus ffmpeg and the Inter font
mkdir voices  # download kokoro-v1.0.onnx and voices-v1.0.bin from the kokoro-onnx GitHub releases (model-files-v1.0)
python make_daily.py --script samples/anchoring_script.json --no-upload   # offline test, writes build/final.mp4
```
