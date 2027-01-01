"""Ask a model to write today's script.json for one topic, then validate it hard.

Default: Google Gemini (free tier, needs GEMINI_API_KEY from Google AI Studio).
Option:  Claude (paid, needs ANTHROPIC_API_KEY), set SCRIPT_MODEL_PROVIDER=claude.
"""
import json, os, re, time
import requests

from render import SCENE_TYPES, POSE_NAMES, FACES, ICONS

PROMPT = """You write 40-50 second vertical stickman explainer Shorts for the MindSketch channel (psychology and cognitive biases).

TOPIC: {name}
HOOK IDEA: {hook_idea}
THE ONLY FACT YOU MAY USE: {fact}

Titles already posted or queued on this channel (do not repeat their topic or wording):
{existing}

Write ONE tiny story about one named stickman (pick a short, common first name) that lives the bias in a relatable everyday moment.
Structure, in this order:
1. hook (1-2 lines, contradiction or a "you" line, lands in under 3 seconds)
2. story (3-4 lines, but/therefore chain, the character makes the mistake)
3. turn (1 line, "But look closer." style reveal)
4. title (1 line that says the bias name once, e.g. "Psychologists call this the {name}.")
5. stat (1-2 lines with the fact in plain words; if the fact has two numbers to compare, put them in "stat")
6. think (1 line, the mechanism: why the brain does this)
7. payoff (1-2 lines, the character changes what they do)
8. end (1 line that echoes the hook so the video loops)

Rules: 110-135 words total, 11-16 lines, 3-14 words per line, contractions, second person where it fits,
no "in this video", no greetings, no "subscribe", no emoji, no hashtags inside lines.
Never state a number, study, year or researcher that is not in THE ONLY FACT. Round down, never up.

Return ONLY JSON, no markdown, in exactly this shape:
{{
 "overlaps_existing": false,
 "title": "curiosity title under 70 characters, starts with Why/How/The, no hashtags",
 "description": "one or two sentences for the post description, no hashtags",
 "character": "Name",
 "lines": [
  {{"text": "...", "scene": "hook", "pose": "shock", "face": "shock", "icon": "phone", "label": "SHORT STICKER"}},
  ...
 ]
}}
Set "overlaps_existing" to true if this topic is already covered by one of the existing titles.
Allowed values:
 scene: {scenes}
 pose: {poses}
 face: {faces}
 icon (optional): {icons}
 label (optional): 1-3 words, max 20 characters, ALL CAPS
On the first story line add "name_tag": the character's name.
On the stat line add "stat": {{"a_label": "max 14 chars", "a_value": number, "b_label": "max 14 chars", "b_value": number, "unit": "%" or "$" or ""}} using only numbers from the fact. Omit "stat" if the fact has no two numbers to compare (then use scene "think" for that line).
On the title line add "title_lines": {title_lines}
On crowd and turn lines you may add "icons": a list of 3-4 icons.
"""


def existing_titles_text(titles):
    return "\n".join(f"- {t}" for t in titles[:80]) or "- (none)"


def call_gemini(prompt):
    key = os.environ["GEMINI_API_KEY"]
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"}}
    r = requests.post(url, headers={"x-goog-api-key": key}, json=body, timeout=120)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def call_claude(prompt):
    import anthropic
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    resp = client.beta.messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-opus-5-5"),
        max_tokens=16000,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError("model declined the request")
    return "".join(b.text for b in resp.content if b.type == "text")


def parse_json(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    return json.loads(raw[raw.index("{"): raw.rindex("}") + 1])


def numbers_in(s):
    return {float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", s)}


def validate(script, topic):
    """Clean the model output in place. Raises ValueError if it can't be used."""
    lines = script.get("lines") or []
    if not (9 <= len(lines) <= 18): raise ValueError(f"{len(lines)} lines")
    words = sum(len(l.get("text", "").split()) for l in lines)
    if not (90 <= words <= 160): raise ValueError(f"{words} words")
    allowed_nums = numbers_in(topic["fact"]) | {0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 10.0}
    scenes = [l.get("scene") for l in lines]
    for need in ("hook", "title", "end"):
        if need not in scenes: raise ValueError(f"no {need} scene")
    for i, l in enumerate(lines):
        l["id"] = f"l{i + 1:02d}"
        l["text"] = re.sub(r"\s+", " ", str(l.get("text", ""))).strip()
        if not l["text"] or len(l["text"].split()) > 18: raise ValueError(f"bad line {i}")
        for n in numbers_in(l["text"]):
            if n not in allowed_nums: raise ValueError(f"number {n} not in the fact")
        if l.get("scene") not in SCENE_TYPES: l["scene"] = "story"
        if l.get("pose") not in POSE_NAMES: l.pop("pose", None)
        if l.get("face") not in FACES: l.pop("face", None)
        if l.get("icon") not in ICONS: l.pop("icon", None)
        if "icons" in l: l["icons"] = [x for x in l["icons"] if x in ICONS][:4] or None
        if l.get("label"):
            l["label"] = str(l["label"]).upper()[:22]
            if any(n not in allowed_nums for n in numbers_in(l["label"])): l.pop("label")
        if l.get("name_tag"): l["name_tag"] = str(l["name_tag"])[:12]
        if l["scene"] == "title": l["title_lines"] = topic["title_lines"]
        if l["scene"] == "stat":
            st = l.get("stat")
            ok = isinstance(st, dict)
            try:
                ok = ok and float(st["a_value"]) in allowed_nums and float(st["b_value"]) in allowed_nums
            except (KeyError, TypeError, ValueError):
                ok = False
            if ok:
                st["a_label"] = str(st.get("a_label", ""))[:16]; st["b_label"] = str(st.get("b_label", ""))[:16]
                st["unit"] = st.get("unit") if st.get("unit") in ("%", "$", "") else ""
            else:
                l.pop("stat", None); l["scene"] = "think"
        nxt = lines[i + 1]["scene"] if i + 1 < len(lines) else None
        l["gap"] = 0.45 if nxt in ("turn", "title") or l["scene"] in ("hook", "turn") else 0.25
    lines[-1]["gap"] = 0.6
    if lines[-1]["scene"] != "end": lines[-1]["scene"] = "end"
    t = re.sub(r"#\w+", "", str(script.get("title", topic["name"]))).strip()[:80]
    script["title"] = t or topic["name"]
    script["description"] = str(script.get("description", ""))[:300]
    script["voice"] = os.environ.get("VOICE", "am_michael"); script["speed"] = float(os.environ.get("VOICE_SPEED", "1.08"))
    script["topic_id"] = topic["id"]
    return script


def write_script(topic, existing_titles, tries=3):
    provider = os.environ.get("SCRIPT_MODEL_PROVIDER", "gemini").lower()
    prompt = PROMPT.format(name=topic["name"], hook_idea=topic["hook_idea"], fact=topic["fact"],
                           existing=existing_titles_text(existing_titles), scenes=", ".join(SCENE_TYPES),
                           poses=", ".join(POSE_NAMES), faces=", ".join(FACES), icons=", ".join(ICONS),
                           title_lines=json.dumps(topic["title_lines"]))
    last = None
    for attempt in range(tries):
        try:
            raw = call_claude(prompt) if provider == "claude" else call_gemini(prompt)
            script = parse_json(raw)
            if script.get("overlaps_existing") is True:
                return None  # caller skips this topic
            return validate(script, topic)
        except (ValueError, KeyError, json.JSONDecodeError, requests.HTTPError) as e:
            last = e; print(f"script attempt {attempt + 1} failed: {e}"); time.sleep(5)
    raise RuntimeError(f"could not get a usable script: {last}")
