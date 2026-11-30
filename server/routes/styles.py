"""Curated + user-saved styles for the generation form.

STYLES mirrors Suno's `generate/get_recommend_styles/` (curated list);
saved styles mirror `prompts/v2` (persisted user styles, SQLite-backed).
"""

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .. import db

router = APIRouter(prefix="/api/styles", tags=["styles"])


def _s(name: str, tags: list[str], prompt: str) -> dict:
    return {"name": name, "tags": tags, "prompt": prompt}


# Curated style presets: short tag lists + a rich one-line style description.
# Grouped by family so the chip row stays browsable; keep `tags` first so the
# client's `normalizeCurated` can build chip keys from them.
STYLES: list[dict] = [
    # --- Hip hop / rap ---
    _s("Hip Hop", ["hip hop", "boom bap", "rap"],
       "Classic boom-bap hip hop with dusty sampled drums, deep upright bass, "
       "vinyl crackle and a confident rap vocal flow"),
    _s("Trap", ["trap", "808", "hi-hat rolls"],
       "Dark trap with booming 808 bass, rapid hi-hat rolls, eerie synth "
       "melodies and a laid-back autotuned vocal"),
    _s("Drill", ["drill", "sliding 808", "UK"],
       "UK drill with sliding 808 patterns, sparse minor-key melody, sharp "
       "snare and a menacing spoken-word delivery"),
    _s("Boom Bap", ["boom bap", "sampled", "90s"],
       "90s-style boom bap with chopped soul samples, punchy kick-snare loops "
       "and turntable scratches"),
    _s("Lo-fi Hip Hop", ["lo-fi hip hop", "chill", "jazzy"],
       "Relaxed lo-fi hip hop with warm vinyl noise, mellow jazz piano loops, "
       "soft boom-bap drums and no vocals"),
    _s("Cloud Rap", ["cloud rap", "ethereal", "reverb"],
       "Hazy cloud rap with washed-out pads, slow trap drums, heavy reverb and "
       "a dreamy half-sung vocal"),
    _s("Phonk", ["phonk", "memphis", "cowbell"],
       "Memphis phonk with distorted 808s, cowbell melodies, gritty vocal chops "
       "and a dark hypnotic groove"),

    # --- Pop ---
    _s("Pop", ["pop", "catchy", "radio"],
       "Bright modern pop with punchy drums, glossy synth layers, infectious "
       "hooks and a polished lead vocal"),
    _s("Synth-pop", ["synth-pop", "80s", "analog"],
       "80s-inspired synth-pop with analog arpeggios, gated drums, shimmering "
       "pads and a confident female vocal"),
    _s("Dream Pop", ["dream pop", "shoegaze", "ethereal"],
       "Dream pop with washed-out guitars, breathy layered vocals, slow "
       "reverb-soaked drums and a hazy romantic atmosphere"),
    _s("City Pop", ["city pop", "80s Japan", "funk"],
       "Japanese city pop with slap bass, glossy electric piano, chorus-drenched "
       "guitars and smooth crooned vocals"),
    _s("Dance Pop", ["dance pop", "four-on-the-floor", "club"],
       "High-energy dance pop with four-on-the-floor kick, sidechained synths, "
       "big drops and a belted chorus"),
    _s("K-Pop", ["k-pop", "idol", "hybrid"],
       "K-pop production with genre-shifting sections, crisp modern drums, "
       "layered group vocals and an anthemic chorus"),
    _s("Hyperpop", ["hyperpop", "glitch", "pitched vocals"],
       "Hyperpop with glitched synths, pitched-up vocal chops, distorted bass "
       "and chaotic maximalist energy"),

    # --- Rock / metal ---
    _s("Rock", ["rock", "electric guitar", "driving"],
       "Driving rock with distorted electric guitars, live drums, gritty bass "
       "and a raw passionate vocal"),
    _s("Indie Rock", ["indie rock", "jangle", "garage"],
       "Indie rock with jangly guitars, loose garage drums, warm bass and a "
       "wry conversational vocal"),
    _s("Alternative Rock", ["alt rock", "grunge", "90s"],
       "90s alternative rock with loud-quiet dynamics, fuzzed guitars, heavy "
       "drums and an angsty vocal"),
    _s("Punk", ["punk", "fast", "raw"],
       "Fast raw punk with buzzsaw guitars, breakneck drums, shouted vocals and "
       "short explosive choruses"),
    _s("Hard Rock", ["hard rock", "riff", "heavy"],
       "Hard rock with a huge guitar riff, thunderous drums, overdriven bass and "
       "a screaming chorus"),
    _s("Metal", ["metal", "heavy", "double kick"],
       "Heavy metal with palm-muted riffs, double-kick drums, harmonized leads "
       "and a powerful aggressive vocal"),
    _s("Metalcore", ["metalcore", "breakdown", "screams"],
       "Metalcore with technical riffs, breakdowns, blast-beat sections and "
       "alternating clean and screamed vocals"),
    _s("Shoegaze", ["shoegaze", "wall of sound", "fuzz"],
       "Shoegaze with a dense wall of fuzzed guitars, buried vocals and "
       "hypnotic drum loops"),

    # --- R&B / soul ---
    _s("R&B", ["r&b", "smooth", "groove"],
       "Smooth contemporary R&B with lush chords, finger-snapped groove, warm "
       "bass and a silky intimate vocal"),
    _s("Neo-Soul", ["neo-soul", "jazzy", "organic"],
       "Neo-soul with live-feel drums, warm keys, jazzy chord extensions and a "
       "soulful expressive vocal"),
    _s("Gospel", ["gospel", "choir", "uplifting"],
       "Uplifting gospel with a full choir, Hammond organ, driving drums and a "
       "powerful lead vocal"),
    _s("Motown", ["motown", "60s soul", "brass"],
       "60s Motown soul with bright brass, tambourine, walking bass and a "
       "passionate group-vocal hook"),
    _s("Funk", ["funk", "slap bass", "syncopated"],
       "Hard funk with syncopated slap bass, tight horns, chicken-scratch guitar "
       "and a commanding vocal"),

    # --- Electronic ---
    _s("Electronic", ["electronic", "synth", "club"],
       "Modern electronic production with punchy drums, evolving synths, "
       "sidechained bass and atmospheric builds"),
    _s("House", ["house", "four-on-the-floor", "deep"],
       "Deep house with four-on-the-floor kicks, filtered chords, warm sub-bass "
       "and a hypnotic groove"),
    _s("Techno", ["techno", "driving", "industrial"],
       "Driving techno with relentless kick drums, metallic percussion, "
       "modulated synths and a dark warehouse atmosphere"),
    _s("Trance", ["trance", "euphoric", "arpeggio"],
       "Euphoric trance with rolling arpeggios, supersaw leads, big breakdowns "
       "and an uplifting build"),
    _s("Drum & Bass", ["drum & bass", "breakbeat", "fast"],
       "Drum and bass with fast chopped breakbeats, deep sub-bass, atmospheric "
       "pads and a driving energy"),
    _s("Dubstep", ["dubstep", "wobble", "bass"],
       "Dubstep with heavy wobble bass, half-time drums, screeching leads and "
       "dark cinematic tension"),
    _s("Synthwave", ["synthwave", "retro", "neon"],
       "Retro synthwave with analog arpeggios, gated drums, neon pads and a "
       "cinematic 80s night-drive mood"),
    _s("Ambient", ["ambient", "drone", "atmospheric"],
       "Ambient soundscape with slow evolving drones, soft textures, distant "
       "field recordings and no percussion"),
    _s("Downtempo", ["downtempo", "chillout", "lounge"],
       "Downtempo chillout with slow broken beats, warm pads, muted trumpet and "
       "a relaxed late-night mood"),
    _s("IDM", ["idm", "glitch", "experimental"],
       "Experimental IDM with glitchy percussion, fractured melodies, "
       "unconventional textures and intricate sound design"),

    # --- Jazz / blues ---
    _s("Jazz", ["jazz", "swing", "improvisation"],
       "Straight-ahead jazz with a swinging rhythm section, walking bass, "
       "improvised horn solos and a smoky club feel"),
    _s("Smooth Jazz", ["smooth jazz", "saxophone", "mellow"],
       "Smooth jazz with a mellow saxophone lead, soft electric piano, gentle "
       "groove and a relaxed sophisticated mood"),
    _s("Bossa Nova", ["bossa nova", "latin", "jazzy"],
       "Breezy bossa nova with nylon-string guitar, subtle latin percussion, "
       "jazzy seventh chords and a soft hushed vocal"),
    _s("Blues", ["blues", "slide guitar", "12-bar"],
       "Raw electric blues with slide guitar, a 12-bar shuffle, harmonica and a "
       "weathered gravelly vocal"),
    _s("Swing", ["swing", "big band", "brass"],
       "Big-band swing with brass stabs, upright bass, brushed drums and a "
       "vintage crooner vocal"),

    # --- Country / folk ---
    _s("Country", ["country", "acoustic", "twang"],
       "Modern country with twangy electric guitar, acoustic strumming, pedal "
       "steel and a heartfelt southern vocal"),
    _s("Bluegrass", ["bluegrass", "banjo", "fiddle"],
       "Fast bluegrass with banjo rolls, fiddle breaks, upright bass and tight "
       "high-lonesome harmonies"),
    _s("Folk", ["folk", "acoustic", "fingerpicked"],
       "Intimate folk with fingerpicked acoustic guitar, soft harmonica, sparse "
       "percussion and a tender storytelling vocal"),
    _s("Americana", ["americana", "roots", "dusty"],
       "Dusty americana with worn acoustic guitars, brushed drums, pedal steel "
       "and a lived-in narrative vocal"),
    _s("Acoustic Folk", ["acoustic folk", "singer-songwriter", "warm"],
       "Warm acoustic folk with gentle guitar picking, close-mic vocals and a "
       "quiet confessional mood"),

    # --- Latin / world ---
    _s("Reggaeton", ["reggaeton", "dembow", "latin"],
       "Reggaeton with the dembow rhythm, deep sub-bass, bright synth hooks and "
       "a rhythmic Spanish-language vocal"),
    _s("Afrobeats", ["afrobeats", "afropop", "percussion"],
       "Afrobeats with rolling percussion, warm bass, melodic guitar licks and a "
       "smooth danceable vocal"),
    _s("Salsa", ["salsa", "latin", "horn section"],
       "Salsa with a driving piano montuno, blazing horn section, timbales and "
       "an energetic call-and-response vocal"),
    _s("Amapiano", ["amapiano", "log drum", "deep house"],
       "Amapiano with signature log-drum basslines, airy pads, sparse percussion "
       "and a laid-back groove"),
    _s("Kwaito", ["kwaito", "south african", "slow groove"],
       "Kwaito with a slow house groove, deep bass, sparse percussion and a "
       "relaxed spoken delivery"),
    _s("Celtic", ["celtic", "fiddle", "tin whistle"],
       "Celtic folk with fiddle, tin whistle, bodhrán and a soaring traditional "
       "vocal melody"),

    # --- Classical / cinematic ---
    _s("Orchestral", ["orchestral", "strings", "cinematic"],
       "Cinematic orchestral score with sweeping strings, brass swells, timpani "
       "and a dramatic build"),
    _s("Piano", ["piano", "solo", "emotional"],
       "Solo piano with expressive dynamics, sustain-pedal washes and a quiet "
       "emotional melody"),
    _s("Chamber", ["chamber", "string quartet", "intimate"],
       "Intimate chamber music with a string quartet, close-miked textures and a "
       "refined delicate arrangement"),
    _s("Epic Trailer", ["epic", "trailer", "hybrid"],
       "Epic hybrid trailer music with massive percussion hits, choir swells, "
       "braams and a rising tension build"),

    # --- Reggae / island ---
    _s("Reggae", ["reggae", "one drop", "roots"],
       "Roots reggae with a one-drop rhythm, warm bass, skanking guitar and a "
       "relaxed conscious vocal"),
    _s("Dancehall", ["dancehall", "riddim", "caribbean"],
       "Dancehall with a hard riddim, syncopated drums, deep bass and a "
       "confident patois vocal"),
    _s("Ska", ["ska", "offbeat", "horn"],
       "Upbeat ska with offbeat guitar stabs, a punchy horn section and a "
       "fast-driving rhythm"),

    # --- Experimental / niche ---
    _s("Vaporwave", ["vaporwave", "slowed", "nostalgic"],
       "Vaporwave with slowed-down samples, lush reverb, nostalgic synth pads "
       "and a dreamy hazy atmosphere"),
    _s("Chillwave", ["chillwave", "lo-fi", "summer"],
       "Chillwave with washed-out synths, tape saturation, lazy beats and a "
       "nostalgic summer haze"),
    _s("Breakbeat", ["breakbeat", "funky", "sampled"],
       "Funky breakbeat with chopped amen drums, rolling bass, sampled stabs and "
       "an energetic groove"),
    _s("Industrial", ["industrial", "noise", "metallic"],
       "Industrial with metallic percussion, distorted synths, mechanical "
       "rhythms and a cold aggressive mood"),
    _s("Post-rock", ["post-rock", "crescendo", "instrumental"],
       "Post-rock with slow-building clean guitars, tremolo picking, cinematic "
       "crescendos and no vocals"),
    _s("Screamo", ["screamo", "emo", "chaotic"],
       "Screamo with chaotic guitars, frantic drums, raw screamed vocals and "
       "sudden melodic breaks"),
    _s("Grunge", ["grunge", "distorted", "sludgy"],
       "Sludgy grunge with down-tuned guitars, heavy fuzz, loose drums and a "
       "disaffected drawl"),
    _s("Trip Hop", ["trip hop", "bristol", "dark"],
       "Dark trip hop with slow breakbeats, deep bass, eerie samples and a "
       "smoky haunting vocal"),
    _s("Garage", ["garage", "2-step", "UK"],
       "UK garage with a 2-step shuffle, chopped vocal samples, sub-bass and a "
       "skippy rhythmic feel"),
    _s("Hardstyle", ["hardstyle", "reverse bass", "kick"],
       "Hardstyle with a distorted reverse bass kick, euphoric leads and a "
       "relentless high-energy drive"),
    _s("Psytrance", ["psytrance", "rolling bass", "trippy"],
       "Psytrance with a rolling acid bassline, layered arpeggios, trippy FX and "
       "a hypnotic driving tempo"),
]


class StyleCreate(BaseModel):
    name: str
    tags: list[str] = Field(default_factory=list)
    prompt: str


@router.get("")
def get_styles():
    return {"styles": STYLES, "saved": db.list_styles()}


@router.post("")
def save_style(req: StyleCreate):
    name = req.name.strip()
    if not name:
        raise HTTPException(400, "name must not be empty")
    existing = {s["name"].casefold() for s in db.list_styles()}
    if name.casefold() in existing:
        raise HTTPException(409, f"style '{name}' already exists")
    style_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    db.execute(
        "INSERT INTO styles (id, name, tags, prompt, created_at) VALUES (?, ?, ?, ?, ?)",
        (style_id, name, json.dumps(req.tags), req.prompt, now),
    )
    return db.get_style(style_id)


@router.delete("/{style_id}")
def delete_style(style_id: str):
    style = db.get_style(style_id)
    if style is None:
        raise HTTPException(404, "style not found")
    db.execute("DELETE FROM styles WHERE id = ?", (style_id,))
    return {"ok": True}
