import argparse
import base64
import html
import json
import os
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

DEFAULT_PLAYLIST_URL = os.environ.get(
    "SPOTIFY_PLAYLIST_URL",
    "https://open.spotify.com/playlist/08khQ55xpAz392s5sZ71sb",
)
DEFAULT_PLAYLIST_NAME = "Tun's Playlist"
DEFAULT_PLAYLIST_SUB = "Spotify · Click để nghe"

STATE_PATH = "data/state.json"
WEATHER_SVG = "assets/weather.svg"
VINYL_SVG = "assets/vinyl.svg"
PET_SVG = "assets/pet.svg"
README_PATH = "README.md"
VN_TZ = timezone(timedelta(hours=7))

WMO_DESC = {
    0: ("Trời quang", "clear"),
    1: ("Ít mây", "partly"),
    2: ("Có mây", "partly"),
    3: ("Nhiều mây", "cloud"),
    45: ("Có sương mù", "cloud"),
    48: ("Sương mù nhẹ", "cloud"),
    51: ("Mưa phùn nhẹ", "rain"),
    53: ("Mưa phùn", "rain"),
    55: ("Mưa phùn dày", "rain"),
    61: ("Mưa nhẹ", "rain"),
    63: ("Mưa vừa", "rain"),
    65: ("Mưa to", "rain"),
    80: ("Mưa rào nhẹ", "rain"),
    81: ("Mưa rào", "rain"),
    82: ("Mưa rào lớn", "rain"),
    95: ("Có dông", "storm"),
    96: ("Mưa dông", "storm"),
    99: ("Dông mạnh", "storm"),
}


def clip_text(text, max_len):
    text = (text or "").strip()
    return text if len(text) <= max_len else text[: max_len - 1].rstrip() + "…"


def default_state():
    now_iso = datetime.now(VN_TZ).isoformat()
    return {
        "pet": {
            "name": "Mochi",
            "hunger": 82,
            "mood": 88,
            "level": 1,
            "xp": 20,
            "interactions": 1,
            "last_action": "@Tunnn-204 vừa đón Mochi về nhà",
            "last_decay": now_iso,
        },
        "weather_cache": {
            "temp": 29,
            "feels_like": 32,
            "humidity": 72,
            "wind": 8,
            "code": 1,
        },
        "music_cache": {
            "badge": "SPOTIFY PLAYLIST",
            "title": DEFAULT_PLAYLIST_NAME,
            "artist": DEFAULT_PLAYLIST_SUB,
            "url": DEFAULT_PLAYLIST_URL,
            "progress": 0.62,
        },
    }


def load_state():
    base = default_state()
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            saved = json.load(f)
        for key in ("pet", "weather_cache", "music_cache"):
            if isinstance(saved.get(key), dict):
                base[key].update(saved[key])
    return base


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------
# 1. THỜI TIẾT + ĐỒNG HỒ / LỜI CHÀO THEO BUỔI (GMT+7)
# ---------------------------------------------------------
def fetch_weather(cache):
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=10.8231&longitude=106.6297"
        "&current=temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code"
        "&timezone=Asia%2FHo_Chi_Minh"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Tunnn-204-Profile"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            cur = data.get("current", {})
            return {
                "temp": round(cur.get("temperature_2m", cache["temp"])),
                "feels_like": round(cur.get("apparent_temperature", cache.get("feels_like", cache["temp"]))),
                "humidity": round(cur.get("relative_humidity_2m", cache["humidity"])),
                "wind": round(cur.get("wind_speed_10m", cache.get("wind", 8))),
                "code": int(cur.get("weather_code", cache["code"])),
            }
    except Exception:
        return cache


def weather_icon_svg(kind, is_night):
    if kind == "clear":
        if is_night:
            return """
              <g class="float-icon">
                <path d="M 358 36 A 20 20 0 1 0 378 66 A 16 16 0 1 1 358 36 Z" fill="#fef08a" stroke="#facc15" stroke-width="1.2"/>
                <circle cx="378" cy="40" r="2.2" fill="#e0f2fe"/>
                <circle cx="386" cy="52" r="1.5" fill="#bae6fd"/>
              </g>"""
        return """
          <g class="float-icon">
            <circle cx="362" cy="55" r="16" fill="#fde047" stroke="#facc15" stroke-width="1.5"/>
            <g stroke="#fbbf24" stroke-width="2.2" stroke-linecap="round">
              <line x1="362" y1="30" x2="362" y2="34"/><line x1="362" y1="76" x2="362" y2="80"/>
              <line x1="337" y1="55" x2="341" y2="55"/><line x1="383" y1="55" x2="387" y2="55"/>
              <line x1="344" y1="37" x2="347" y2="40"/><line x1="377" y1="70" x2="380" y2="73"/>
              <line x1="380" y1="37" x2="377" y2="40"/><line x1="347" y1="70" x2="344" y2="73"/>
            </g>
          </g>"""
    if kind == "partly":
        orb = (
            '<path d="M 372 34 A 13 13 0 1 0 385 52 A 10 10 0 1 1 372 34 Z" fill="#fef08a"/>'
            if is_night
            else '<circle cx="373" cy="46" r="12" fill="#fde047"/>'
        )
        return f"""
          <g class="float-icon">
            {orb}
            <path d="M 338 70 H 374 A 10 10 0 0 0 374 50 A 13 13 0 0 0 349 47 A 11 11 0 0 0 338 70 Z" fill="#ffffff" stroke="#93c5fd" stroke-width="1.4"/>
          </g>"""
    if kind in ("rain", "storm"):
        bolt = (
            '<polygon points="359,66 353,78 360,78 356,88 368,74 361,74" fill="#facc15"/>'
            if kind == "storm"
            else '<line x1="348" y1="73" x2="345" y2="82" stroke="#38bdf8" stroke-width="2.4" stroke-linecap="round"/>'
                 '<line x1="360" y1="74" x2="357" y2="84" stroke="#60a5fa" stroke-width="2.4" stroke-linecap="round"/>'
                 '<line x1="372" y1="73" x2="369" y2="82" stroke="#38bdf8" stroke-width="2.4" stroke-linecap="round"/>'
        )
        return f"""
          <g class="float-icon">
            <path d="M 338 68 H 376 A 10 10 0 0 0 376 48 A 14 14 0 0 0 349 45 A 11 11 0 0 0 338 68 Z" fill="#e0f2fe" stroke="#60a5fa" stroke-width="1.4"/>
            {bolt}
          </g>"""
    return """
      <g class="float-icon">
        <path d="M 336 69 H 376 A 10 10 0 0 0 376 49 A 14 14 0 0 0 349 46 A 11 11 0 0 0 336 69 Z" fill="#ffffff" stroke="#93c5fd" stroke-width="1.4"/>
      </g>"""


def render_weather_svg(weather):
    now = datetime.now(VN_TZ)
    hour = now.hour
    time_str = now.strftime("%H:%M")
    date_str = now.strftime("%d/%m/%Y")
    is_night = hour >= 18 or hour < 5

    if 5 <= hour < 11:
        greeting = "Chào buổi sáng"
        g1, g2, g3 = "#f0f9ff", "#e0f2fe", "#bae6fd"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 11 <= hour < 14:
        greeting = "Chào buổi trưa"
        g1, g2, g3 = "#ecfeff", "#e0f2fe", "#bfdbfe"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 14 <= hour < 18:
        greeting = "Chào buổi chiều"
        g1, g2, g3 = "#f0f9ff", "#dbeafe", "#c7d2fe"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 18 <= hour < 22:
        greeting = "Chào buổi tối"
        g1, g2, g3 = "#1e293b", "#1e3a5f", "#172554"
        title_col, sub_col, pill_bg = "#f0f9ff", "#bae6fd", "#0f172a"
    else:
        greeting = "Chào cú đêm"
        g1, g2, g3 = "#0f172a", "#1e293b", "#1e3a5f"
        title_col, sub_col, pill_bg = "#e0f2fe", "#93c5fd", "#0b1120"

    desc, kind = WMO_DESC.get(weather["code"], ("Trời đẹp", "partly"))
    border_col = "#38bdf8" if is_night else "#bae6fd"
    temp_col = "#7dd3fc" if is_night else "#2563eb"
    icon_markup = weather_icon_svg(kind, is_night)
    meta_txt = f"{desc} · Cảm giác {weather['feels_like']}°C · Ẩm {weather['humidity']}%"

    svg = f"""<svg width="420" height="175" viewBox="0 0 420 175" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="wBg" x1="0" y1="0" x2="420" y2="175" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="{g1}"/>
      <stop offset="55%" stop-color="{g2}"/>
      <stop offset="100%" stop-color="{g3}"/>
    </linearGradient>
    <clipPath id="wClip">
      <rect width="420" height="175" rx="16"/>
    </clipPath>
  </defs>
  <style>
    .w-badge {{ font: 700 10px 'Segoe UI', system-ui, sans-serif; fill: #38bdf8; letter-spacing: 0.9px; }}
    .w-greet {{ font: 800 22px 'Segoe UI', system-ui, sans-serif; fill: {title_col}; }}
    .w-clock {{ font: 600 12.5px 'SFMono-Regular', Consolas, monospace; fill: {sub_col}; }}
    .w-temp  {{ font: 800 38px 'Segoe UI', system-ui, sans-serif; fill: {temp_col}; }}
    .w-meta  {{ font: 600 11px 'Segoe UI', system-ui, sans-serif; fill: {sub_col}; }}
    .float-icon {{ animation: floatY 3.8s ease-in-out infinite; }}
    @keyframes floatY {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-5px); }}
    }}
  </style>
  <g clip-path="url(#wClip)">
    <rect width="420" height="175" fill="url(#wBg)"/>
    <circle cx="370" cy="40" r="85" fill="#7dd3fc" opacity="0.18"/>
    <circle cx="40" cy="165" r="75" fill="#60a5fa" opacity="0.16"/>
    <rect x="0.75" y="0.75" width="418.5" height="173.5" rx="15.5" stroke="{border_col}" stroke-opacity="0.65" stroke-width="1.5"/>

    <rect x="22" y="22" width="136" height="23" rx="11.5" fill="{pill_bg}" fill-opacity="0.75" stroke="#7dd3fc" stroke-opacity="0.5"/>
    <text x="90" y="37" text-anchor="middle" class="w-badge">TP. HỒ CHÍ MINH</text>

    <text x="22" y="80" class="w-greet">{html.escape(greeting)}</text>
    <text x="22" y="104" class="w-clock">{time_str} GMT+7 · {date_str}</text>

    <rect x="22" y="124" width="268" height="28" rx="10" fill="{pill_bg}" fill-opacity="0.65" stroke="#93c5fd" stroke-opacity="0.4"/>
    <text x="34" y="142" class="w-meta">{html.escape(meta_txt)}</text>

    {icon_markup}
    <text x="360" y="142" text-anchor="middle" class="w-temp">{weather["temp"]}°C</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(WEATHER_SVG), exist_ok=True)
    with open(WEATHER_SVG, "w", encoding="utf-8") as f:
        f.write(svg)


# ---------------------------------------------------------
# 2. ĐĨA THAN SPOTIFY (ĐỒNG BỘ PLAYLIST HOẶC NOW PLAYING)
# ---------------------------------------------------------
def fetch_spotify_token(client_id, client_secret, refresh_token):
    auth = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("utf-8")
    body = urllib.parse.urlencode(
        {"grant_type": "refresh_token", "refresh_token": refresh_token}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://accounts.spotify.com/api/token",
        data=body,
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8")).get("access_token")


def fetch_spotify_music(cache):
    client_id = os.environ.get("SPOTIFY_CLIENT_ID", "").strip()
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("SPOTIFY_REFRESH_TOKEN", "").strip()

    if client_id and client_secret and refresh_token:
        try:
            token = fetch_spotify_token(client_id, client_secret, refresh_token)
            if token:
                headers = {"Authorization": f"Bearer {token}"}
                req = urllib.request.Request(
                    "https://api.spotify.com/v1/me/player/currently-playing",
                    headers=headers,
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8"))
                        item = data.get("item")
                        if item:
                            dur = max(1, item.get("duration_ms", 1))
                            prog = min(0.96, max(0.08, data.get("progress_ms", 0) / dur))
                            artists = ", ".join(a["name"] for a in item.get("artists", []))
                            return {
                                "badge": "NOW PLAYING",
                                "title": item.get("name", DEFAULT_PLAYLIST_NAME),
                                "artist": artists or "Spotify",
                                "url": item.get("external_urls", {}).get("spotify", DEFAULT_PLAYLIST_URL),
                                "progress": round(prog, 2),
                            }

                req_recent = urllib.request.Request(
                    "https://api.spotify.com/v1/me/player/recently-played?limit=1",
                    headers=headers,
                )
                with urllib.request.urlopen(req_recent, timeout=10) as resp:
                    items = json.loads(resp.read().decode("utf-8")).get("items", [])
                    if items:
                        track = items[0].get("track", {})
                        artists = ", ".join(a["name"] for a in track.get("artists", []))
                        return {
                            "badge": "RECENTLY PLAYED",
                            "title": track.get("name", DEFAULT_PLAYLIST_NAME),
                            "artist": artists or "Spotify",
                            "url": track.get("external_urls", {}).get("spotify", DEFAULT_PLAYLIST_URL),
                            "progress": 0.72,
                        }
        except Exception:
            pass

    playlist_url = DEFAULT_PLAYLIST_URL
    try:
        oembed = "https://open.spotify.com/oembed?url=" + urllib.parse.quote(playlist_url, safe="")
        req = urllib.request.Request(oembed, headers={"User-Agent": "Tunnn-204-Profile"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            info = json.loads(resp.read().decode("utf-8"))
            title = info.get("title") or DEFAULT_PLAYLIST_NAME
            return {
                "badge": "SPOTIFY PLAYLIST",
                "title": title,
                "artist": DEFAULT_PLAYLIST_SUB,
                "url": playlist_url,
                "progress": 0.62,
            }
    except Exception:
        return {
            "badge": "SPOTIFY PLAYLIST",
            "title": cache.get("title") or DEFAULT_PLAYLIST_NAME,
            "artist": DEFAULT_PLAYLIST_SUB,
            "url": playlist_url,
            "progress": 0.62,
        }


def render_vinyl_svg(music):
    badge = html.escape(clip_text(music.get("badge", "SPOTIFY PLAYLIST"), 18))
    title = html.escape(clip_text(music.get("title", DEFAULT_PLAYLIST_NAME), 21))
    artist = html.escape(clip_text(music.get("artist", DEFAULT_PLAYLIST_SUB), 29))
    prog = min(0.95, max(0.1, float(music.get("progress", 0.62))))
    bar_total = 232
    bar_fill = int(bar_total * prog)
    knob_x = 162 + bar_fill

    svg = f"""<svg width="420" height="175" viewBox="0 0 420 175" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="vBg" x1="0" y1="0" x2="420" y2="175" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f0f9ff"/>
      <stop offset="55%" stop-color="#e0f2fe"/>
      <stop offset="100%" stop-color="#dbeafe"/>
    </linearGradient>
    <radialGradient id="discGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#334155"/>
      <stop offset="65%" stop-color="#0f172a"/>
      <stop offset="100%" stop-color="#1e293b"/>
    </radialGradient>
    <linearGradient id="labelGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#7dd3fc"/>
      <stop offset="100%" stop-color="#60a5fa"/>
    </linearGradient>
    <clipPath id="vClip">
      <rect width="420" height="175" rx="16"/>
    </clipPath>
  </defs>

  <style>
    .v-badge {{ font: 700 10px 'Segoe UI', system-ui, sans-serif; fill: #0284c7; letter-spacing: 0.9px; }}
    .v-title {{ font: 800 17.5px 'Segoe UI', system-ui, sans-serif; fill: #1e3a5f; }}
    .v-artist {{ font: 500 11.5px 'SFMono-Regular', Consolas, monospace; fill: #475569; }}
    .v-time {{ font: 700 10px 'SFMono-Regular', Consolas, monospace; fill: #0284c7; }}

    .spin {{ animation: spin 5.5s linear infinite; }}
    .arm {{ animation: armBob 3s ease-in-out infinite; }}
    .dot-pulse {{ animation: pulse 1.8s ease-in-out infinite; }}

    .b1 {{ animation: eq1 0.9s ease-in-out infinite; }}
    .b2 {{ animation: eq2 0.7s ease-in-out infinite; }}
    .b3 {{ animation: eq3 1.05s ease-in-out infinite; }}
    .b4 {{ animation: eq2 0.8s ease-in-out infinite 0.15s; }}
    .b5 {{ animation: eq1 0.65s ease-in-out infinite 0.1s; }}
    .b6 {{ animation: eq3 0.95s ease-in-out infinite 0.2s; }}
    .b7 {{ animation: eq2 0.75s ease-in-out infinite 0.05s; }}
    .b8 {{ animation: eq1 0.85s ease-in-out infinite 0.25s; }}

    @keyframes spin {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes armBob {{ 0%, 100% {{ transform: rotate(0deg); }} 50% {{ transform: rotate(1.5deg); }} }}
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    @keyframes eq1 {{ 0%, 100% {{ transform: scaleY(0.25); }} 50% {{ transform: scaleY(1); }} }}
    @keyframes eq2 {{ 0%, 100% {{ transform: scaleY(0.95); }} 50% {{ transform: scaleY(0.2); }} }}
    @keyframes eq3 {{ 0%, 100% {{ transform: scaleY(0.45); }} 40% {{ transform: scaleY(0.9); }} 75% {{ transform: scaleY(0.2); }} }}
  </style>

  <g clip-path="url(#vClip)">
    <rect width="420" height="175" fill="url(#vBg)"/>
    <circle cx="385" cy="25" r="90" fill="#bae6fd" opacity="0.45"/>
    <circle cx="65" cy="160" r="85" fill="#93c5fd" opacity="0.3"/>
    <rect x="0.75" y="0.75" width="418.5" height="173.5" rx="15.5" stroke="#bae6fd" stroke-width="1.5"/>

    <g transform="translate(82, 88)">
      <circle cx="3" cy="5" r="56" fill="#0f172a" opacity="0.14"/>
      <g class="spin">
        <circle cx="0" cy="0" r="56" fill="url(#discGrad)" stroke="#334155" stroke-width="1.5"/>
        <circle cx="0" cy="0" r="48" fill="none" stroke="#475569" stroke-width="0.7" opacity="0.55"/>
        <circle cx="0" cy="0" r="40" fill="none" stroke="#475569" stroke-width="0.7" opacity="0.45"/>
        <circle cx="0" cy="0" r="32" fill="none" stroke="#475569" stroke-width="0.7" opacity="0.55"/>
        <path d="M -38 -28 A 47 47 0 0 1 -10 -46" stroke="#bae6fd" stroke-width="2.5" stroke-linecap="round" opacity="0.32"/>
        <path d="M 38 28 A 47 47 0 0 1 10 46" stroke="#bae6fd" stroke-width="2.5" stroke-linecap="round" opacity="0.25"/>
        <circle cx="0" cy="0" r="20" fill="url(#labelGrad)" stroke="#e0f2fe" stroke-width="1.5"/>
        <circle cx="0" cy="0" r="5" fill="#f0f9ff" stroke="#1e3a5f" stroke-width="1.5"/>
        <circle cx="0" cy="-12" r="2" fill="#f0f9ff" opacity="0.85"/>
      </g>
    </g>

    <g transform="translate(136, 30)">
      <g class="arm">
        <circle cx="0" cy="0" r="7" fill="#cbd5e1" stroke="#64748b" stroke-width="1.5"/>
        <path d="M 0 3 L -4 44 L -16 64" stroke="#64748b" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
        <rect x="-21" y="59" width="9" height="13" rx="2" transform="rotate(28 -16 65)" fill="#1e3a5f"/>
      </g>
    </g>

    <rect x="162" y="24" width="136" height="22" rx="11" fill="#ffffff" fill-opacity="0.82" stroke="#93c5fd" stroke-width="1"/>
    <circle class="dot-pulse" cx="174" cy="35" r="3.2" fill="#22c55e"/>
    <text x="183" y="39" class="v-badge">{badge}</text>

    <text x="162" y="75" class="v-title">{title}</text>
    <text x="162" y="96" class="v-artist">{artist}</text>

    <g transform="translate(162, 136)">
      <rect class="b1" x="0"  y="-24" width="5" height="24" rx="2.5" fill="#38bdf8"/>
      <rect class="b2" x="10" y="-24" width="5" height="24" rx="2.5" fill="#60a5fa"/>
      <rect class="b3" x="20" y="-24" width="5" height="24" rx="2.5" fill="#3b82f6"/>
      <rect class="b4" x="30" y="-24" width="5" height="24" rx="2.5" fill="#7dd3fc"/>
      <rect class="b5" x="40" y="-24" width="5" height="24" rx="2.5" fill="#38bdf8"/>
      <rect class="b6" x="50" y="-24" width="5" height="24" rx="2.5" fill="#60a5fa"/>
      <rect class="b7" x="60" y="-24" width="5" height="24" rx="2.5" fill="#93c5fd"/>
      <rect class="b8" x="70" y="-24" width="5" height="24" rx="2.5" fill="#38bdf8"/>
      <text x="88" y="-6" class="v-time">OPEN SPOTIFY</text>
    </g>

    <rect x="162" y="148" width="{bar_total}" height="5" rx="2.5" fill="#bae6fd"/>
    <rect x="162" y="148" width="{bar_fill}" height="5" rx="2.5" fill="#3b82f6"/>
    <circle cx="{knob_x}" cy="150.5" r="4.5" fill="#1e3a5f" stroke="#ffffff" stroke-width="1.5"/>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(VINYL_SVG), exist_ok=True)
    with open(VINYL_SVG, "w", encoding="utf-8") as f:
        f.write(svg)


def update_readme_music_link(music):
    if not os.path.exists(README_PATH):
        return
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    music_url = music.get("url") or DEFAULT_PLAYLIST_URL
    new_block = (
        "<!-- BENTO_ROW_START -->\n"
        '<div align="center">\n'
        '  <img src="./assets/weather.svg" width="48%" alt="Weather &amp; Greeting" />\n'
        f'  <a href="{music_url}" target="_blank">\n'
        '    <img src="./assets/vinyl.svg" width="48%" alt="Spotify Vinyl Player" />\n'
        "  </a>\n"
        "</div>\n"
        "<!-- BENTO_ROW_END -->"
    )
    pattern = r"<!-- BENTO_ROW_START -->.*?<!-- BENTO_ROW_END -->"
    if re.search(pattern, content, flags=re.DOTALL):
        updated = re.sub(pattern, lambda _: new_block, content, flags=re.DOTALL)
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)


# ---------------------------------------------------------
# 3. NUÔI THÚ ẢO CHUNG (MOCHI)
# ---------------------------------------------------------
def decay_pet_if_needed(pet):
    now = datetime.now(VN_TZ)
    try:
        last = datetime.fromisoformat(pet.get("last_decay", now.isoformat()))
    except ValueError:
        last = now
    hours = (now - last).total_seconds() / 3600.0
    if hours >= 6:
        steps = int(hours // 6)
        pet["hunger"] = max(10, pet["hunger"] - steps * 6)
        pet["mood"] = max(15, pet["mood"] - steps * 4)
        pet["last_decay"] = now.isoformat()


def handle_pet_action(state, action, user):
    pet = state["pet"]
    if action == "feed":
        pet["hunger"] = min(100, pet["hunger"] + 22)
        pet["mood"] = min(100, pet["mood"] + 6)
        pet["xp"] += 15
        pet["last_action"] = f"@{user} vừa cho {pet['name']} ăn"
        reply = f"Cảm ơn @{user}. {pet['name']} đã ăn no (Độ no: {pet['hunger']}%, Tâm trạng: {pet['mood']}%)."
    elif action == "play":
        pet["mood"] = min(100, pet["mood"] + 22)
        pet["hunger"] = max(5, pet["hunger"] - 5)
        pet["xp"] += 15
        pet["last_action"] = f"@{user} vừa chơi cùng {pet['name']}"
        reply = f"Cảm ơn @{user} đã chơi cùng {pet['name']} (Tâm trạng: {pet['mood']}%, Độ no: {pet['hunger']}%)."
    elif action == "nap":
        pet["mood"] = min(100, pet["mood"] + 12)
        pet["hunger"] = min(100, pet["hunger"] + 8)
        pet["xp"] += 10
        pet["last_action"] = f"@{user} vừa ru {pet['name']} ngủ"
        reply = f"{pet['name']} vừa nghỉ ngơi một chút nhờ @{user} (Độ no: {pet['hunger']}%, Tâm trạng: {pet['mood']}%)."
    else:
        return "Lệnh chăm thú không hợp lệ."

    pet["interactions"] = pet.get("interactions", 0) + 1
    while pet["xp"] >= 100:
        pet["xp"] -= 100
        pet["level"] += 1
        reply += f" {pet['name']} vừa lên **Level {pet['level']}**."
    return reply


def render_pet_svg(pet):
    hunger = pet["hunger"]
    mood = pet["mood"]
    xp = pet["xp"]
    level = pet["level"]
    last_act = html.escape(clip_text(pet["last_action"], 56))

    if hunger < 35:
        status_txt, status_col = "Đang đói bụng", "#f97316"
        face = (
            '<circle cx="106" cy="116" r="4" fill="#1e3a5f"/>'
            '<circle cx="144" cy="116" r="4" fill="#1e3a5f"/>'
            '<path d="M 118 131 Q 125 124 132 131" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
        )
        deco = ""
    elif mood < 40:
        status_txt, status_col = "Hơi buồn ngủ", "#6366f1"
        face = (
            '<path d="M 100 118 Q 106 122 112 118" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
            '<path d="M 138 118 Q 144 122 150 118" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
            '<circle cx="125" cy="129" r="3" fill="#1e3a5f"/>'
        )
        deco = '<text x="168" y="82" font-size="14" fill="#3b82f6" font-weight="700" class="float-deco">Zzz</text>'
    else:
        status_txt, status_col = "Vui vẻ & Khỏe mạnh", "#0284c7"
        face = (
            '<g class="blink">'
            '<circle cx="106" cy="115" r="4.5" fill="#1e3a5f"/>'
            '<circle cx="104.5" cy="113.5" r="1.5" fill="#ffffff"/>'
            '<circle cx="144" cy="115" r="4.5" fill="#1e3a5f"/>'
            '<circle cx="142.5" cy="113.5" r="1.5" fill="#ffffff"/>'
            "</g>"
            '<path d="M 118 124 Q 125 131 132 124" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
        )
        deco = ""

    bar_w = 530
    hunger_w = max(10, int(bar_w * hunger / 100))
    mood_w = max(10, int(bar_w * mood / 100))
    xp_w = max(8, int(bar_w * xp / 100))

    svg = f"""<svg width="850" height="205" viewBox="0 0 850 205" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="pBg" x1="0" y1="0" x2="850" y2="205" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#f0f9ff"/>
      <stop offset="50%" stop-color="#e0f2fe"/>
      <stop offset="100%" stop-color="#dbeafe"/>
    </linearGradient>
    <linearGradient id="bodyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#bae6fd"/>
      <stop offset="100%" stop-color="#7dd3fc"/>
    </linearGradient>
    <clipPath id="pClip">
      <rect width="850" height="205" rx="16"/>
    </clipPath>
  </defs>
  <style>
    .p-title {{ font: 800 22px 'Segoe UI', system-ui, sans-serif; fill: #1e3a5f; }}
    .p-lv    {{ font: 700 12px 'SFMono-Regular', Consolas, monospace; fill: #0284c7; }}
    .p-stat  {{ font: 700 12px 'Segoe UI', system-ui, sans-serif; fill: #334155; }}
    .p-val   {{ font: 700 12px 'SFMono-Regular', Consolas, monospace; fill: #1e3a5f; }}
    .p-log   {{ font: 500 12px 'SFMono-Regular', Consolas, monospace; fill: #475569; }}
    .p-badge {{ font: 700 11px 'Segoe UI', system-ui, sans-serif; fill: {status_col}; }}
    .bounce  {{ animation: bounce 2.6s ease-in-out infinite; }}
    .float-deco {{ animation: deco 2.8s ease-in-out infinite; }}
    .blink   {{ animation: blink 4.2s infinite; transform-origin: 125px 115px; }}
    @keyframes bounce {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-7px); }} }}
    @keyframes deco {{ 0%, 100% {{ transform: translateY(0px); opacity: 0.95; }} 50% {{ transform: translateY(-8px); opacity: 0.45; }} }}
    @keyframes blink {{ 0%, 94%, 100% {{ transform: scaleY(1); }} 97% {{ transform: scaleY(0.1); }} }}
  </style>

  <g clip-path="url(#pClip)">
    <rect width="850" height="205" fill="url(#pBg)"/>
    <rect x="0.75" y="0.75" width="848.5" height="203.5" rx="15.5" stroke="#bae6fd" stroke-width="1.5"/>

    <rect x="22" y="20" width="206" height="165" rx="14" fill="#ffffff" fill-opacity="0.75" stroke="#bae6fd" stroke-width="1.3"/>
    <ellipse cx="125" cy="158" rx="46" ry="9" fill="#bae6fd" opacity="0.65"/>

    <g class="bounce">
      <path d="M 86 92 L 94 70 L 112 84 Z" fill="#93c5fd" stroke="#60a5fa" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M 164 92 L 156 70 L 138 84 Z" fill="#93c5fd" stroke="#60a5fa" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M 75 126 C 75 90 96 78 125 78 C 154 78 175 90 175 126 C 175 147 156 154 125 154 C 94 154 75 147 75 126 Z" fill="url(#bodyGrad)" stroke="#60a5fa" stroke-width="1.8"/>
      <ellipse cx="102" cy="94" rx="12" ry="5" transform="rotate(-18 102 94)" fill="#ffffff" opacity="0.6"/>
      <ellipse cx="94" cy="124" rx="7" ry="4" fill="#fda4af" opacity="0.65"/>
      <ellipse cx="156" cy="124" rx="7" ry="4" fill="#fda4af" opacity="0.65"/>
      {face}
    </g>
    {deco}

    <text x="256" y="46" class="p-title">{html.escape(pet["name"])}</text>
    <rect x="332" y="28" width="58" height="22" rx="11" fill="#ffffff" stroke="#93c5fd"/>
    <text x="361" y="43" text-anchor="middle" class="p-lv">Lv.{level}</text>

    <rect x="656" y="26" width="164" height="26" rx="13" fill="#ffffff" fill-opacity="0.88" stroke="#bae6fd"/>
    <text x="738" y="43" text-anchor="middle" class="p-badge">{html.escape(status_txt)}</text>

    <text x="256" y="80" class="p-stat">Độ no (Hunger)</text>
    <text x="786" y="80" text-anchor="end" class="p-val">{hunger}%</text>
    <rect x="256" y="88" width="{bar_w}" height="12" rx="6" fill="#ffffff" stroke="#bae6fd"/>
    <rect x="256" y="88" width="{hunger_w}" height="12" rx="6" fill="#38bdf8"/>

    <text x="256" y="122" class="p-stat">Tâm trạng (Mood)</text>
    <text x="786" y="122" text-anchor="end" class="p-val">{mood}%</text>
    <rect x="256" y="130" width="{bar_w}" height="12" rx="6" fill="#ffffff" stroke="#bae6fd"/>
    <rect x="256" y="130" width="{mood_w}" height="12" rx="6" fill="#60a5fa"/>

    <rect x="256" y="152" width="{bar_w}" height="5" rx="2.5" fill="#e2e8f0"/>
    <rect x="256" y="152" width="{xp_w}" height="5" rx="2.5" fill="#818cf8"/>

    <text x="256" y="180" class="p-log">{last_act} · Tổng lượt chăm: {pet.get("interactions", 1)}</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(PET_SVG), exist_ok=True)
    with open(PET_SVG, "w", encoding="utf-8") as f:
        f.write(svg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--event", default="schedule")
    parser.add_argument("--title", default="")
    parser.add_argument("--user", default="Tunnn-204")
    parser.add_argument("--reply-file", default="")
    args = parser.parse_args()

    state = load_state()
    reply = ""

    if args.event == "issues":
        title = args.title.strip().lower()
        user = args.user.strip() or "guest"
        if title.startswith("pet:"):
            reply = handle_pet_action(state, title.split(":", 1)[1], user)
    else:
        decay_pet_if_needed(state["pet"])

    weather = fetch_weather(state["weather_cache"])
    state["weather_cache"] = weather

    music = fetch_spotify_music(state["music_cache"])
    state["music_cache"] = music

    render_weather_svg(weather)
    render_vinyl_svg(music)
    render_pet_svg(state["pet"])
    update_readme_music_link(music)
    save_state(state)

    if args.reply_file and reply:
        with open(args.reply_file, "w", encoding="utf-8") as f:
            f.write(reply)


if __name__ == "__main__":
    main()
