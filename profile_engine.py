import argparse
import html
import json
import os
import random
import re
import urllib.request
from datetime import datetime, timedelta, timezone

REPO = "Tunnn-204/Tunnn-204"
STATE_PATH = "data/state.json"
WEATHER_SVG = "assets/weather.svg"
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

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]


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
            "last_action": "@Tunnn-204 vừa đón Mochi về nhà 🩵",
            "last_decay": now_iso,
        },
        "ttt": {
            "board": [""] * 9,
            "status": "playing",
            "last_move": "Chưa có nước đi nào — bạn đi trước (❌)!",
            "scores": {"players": 0, "bot": 0, "draws": 0},
        },
        "weather_cache": {
            "temp": 29,
            "humidity": 72,
            "code": 1,
        },
    }


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_state()


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------
# 1. THỜI TIẾT + ĐỒNG HỒ / LỜI CHÀO THEO BUỔI
# ---------------------------------------------------------
def fetch_weather(cache):
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=10.8231&longitude=106.6297"
        "&current=temperature_2m,relative_humidity_2m,weather_code"
        "&timezone=Asia%2FHo_Chi_Minh"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Tunnn-204-Profile"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            cur = data.get("current", {})
            return {
                "temp": round(cur.get("temperature_2m", cache["temp"])),
                "humidity": round(cur.get("relative_humidity_2m", cache["humidity"])),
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
    if kind == "rain" or kind == "storm":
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
        greeting = "Chào buổi sáng ☀️"
        g1, g2, g3 = "#f0f9ff", "#e0f2fe", "#bae6fd"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 11 <= hour < 14:
        greeting = "Chào buổi trưa 🌤️"
        g1, g2, g3 = "#ecfeff", "#e0f2fe", "#bfdbfe"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 14 <= hour < 18:
        greeting = "Chào buổi chiều ⛅"
        g1, g2, g3 = "#f0f9ff", "#dbeafe", "#c7d2fe"
        title_col, sub_col, pill_bg = "#1e3a5f", "#475569", "#ffffff"
    elif 18 <= hour < 22:
        greeting = "Chào buổi tối 🌙"
        g1, g2, g3 = "#1e293b", "#1e3a5f", "#172554"
        title_col, sub_col, pill_bg = "#f0f9ff", "#bae6fd", "#0f172a"
    else:
        greeting = "Cú đêm chăm chỉ 🌌"
        g1, g2, g3 = "#0f172a", "#1e293b", "#1e3a5f"
        title_col, sub_col, pill_bg = "#e0f2fe", "#93c5fd", "#0b1120"

    desc, kind = WMO_DESC.get(weather["code"], ("Trời đẹp", "partly"))
    border_col = "#38bdf8" if is_night else "#bae6fd"
    temp_col = "#7dd3fc" if is_night else "#2563eb"
    icon_markup = weather_icon_svg(kind, is_night)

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
    .w-badge {{ font: 700 10px 'Segoe UI', system-ui, sans-serif; fill: #38bdf8; letter-spacing: 0.8px; }}
    .w-greet {{ font: 800 21px 'Segoe UI', system-ui, sans-serif; fill: {title_col}; }}
    .w-clock {{ font: 600 13px 'SFMono-Regular', Consolas, monospace; fill: {sub_col}; }}
    .w-temp  {{ font: 800 38px 'Segoe UI', system-ui, sans-serif; fill: {temp_col}; }}
    .w-meta  {{ font: 600 12px 'Segoe UI', system-ui, sans-serif; fill: {sub_col}; }}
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

    <rect x="22" y="22" width="166" height="23" rx="11.5" fill="{pill_bg}" fill-opacity="0.75" stroke="#7dd3fc" stroke-opacity="0.5"/>
    <text x="34" y="37" class="w-badge">📍 TP. HỒ CHÍ MINH</text>

    <text x="22" y="80" class="w-greet">{html.escape(greeting)}</text>
    <text x="22" y="104" class="w-clock">🕒 {time_str} GMT+7 · {date_str}</text>

    <rect x="22" y="124" width="234" height="28" rx="10" fill="{pill_bg}" fill-opacity="0.65" stroke="#93c5fd" stroke-opacity="0.4"/>
    <text x="34" y="142" class="w-meta">{html.escape(desc)} · Độ ẩm {weather["humidity"]}%</text>

    {icon_markup}
    <text x="360" y="142" text-anchor="middle" class="w-temp">{weather["temp"]}°C</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(WEATHER_SVG), exist_ok=True)
    with open(WEATHER_SVG, "w", encoding="utf-8") as f:
        f.write(svg)


# ---------------------------------------------------------
# 2. NUÔI THÚ ẢO CHUNG (TAMAGOTCHI XANH PASTEL)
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
        pet["last_action"] = f"@{user} vừa cho {pet['name']} ăn bánh 🍰"
        reply = f"Cảm ơn @{user}! {pet['name']} đã măm măm ngon lành (Độ no: {pet['hunger']}%, Tâm trạng: {pet['mood']}%)."
    elif action == "play":
        pet["mood"] = min(100, pet["mood"] + 22)
        pet["hunger"] = max(5, pet["hunger"] - 5)
        pet["xp"] += 15
        pet["last_action"] = f"@{user} vừa xoa đầu & chơi cùng {pet['name']} 🩵"
        reply = f"Yay! {pet['name']} rất thích chơi với @{user} (Tâm trạng: {pet['mood']}%, Độ no: {pet['hunger']}%)."
    elif action == "nap":
        pet["mood"] = min(100, pet["mood"] + 12)
        pet["hunger"] = min(100, pet["hunger"] + 8)
        pet["xp"] += 10
        pet["last_action"] = f"@{user} vừa ru {pet['name']} ngủ trưa 💤"
        reply = f"{pet['name']} vừa chợp mắt một chút nhờ @{user} (Độ no: {pet['hunger']}%, Tâm trạng: {pet['mood']}%)."
    else:
        return "Lệnh chăm thú không hợp lệ."

    pet["interactions"] = pet.get("interactions", 0) + 1
    while pet["xp"] >= 100:
        pet["xp"] -= 100
        pet["level"] += 1
        reply += f" 🎉 Chúc mừng! {pet['name']} vừa lên **Level {pet['level']}**!"
    return reply


def render_pet_svg(pet):
    hunger = pet["hunger"]
    mood = pet["mood"]
    xp = pet["xp"]
    level = pet["level"]
    last_act = html.escape(pet["last_action"][:56])

    if hunger < 35:
        status_txt, status_col = "Đang đói bụng 🍰", "#f97316"
        face = (
            '<circle cx="106" cy="116" r="4" fill="#1e3a5f"/>'
            '<circle cx="144" cy="116" r="4" fill="#1e3a5f"/>'
            '<path d="M 118 131 Q 125 124 132 131" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
        )
        deco = '<text x="166" y="84" font-size="18" class="float-deco">💭🍰</text>'
    elif mood < 40:
        status_txt, status_col = "Hơi buồn ngủ 💤", "#6366f1"
        face = (
            '<path d="M 100 118 Q 106 122 112 118" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
            '<path d="M 138 118 Q 144 122 150 118" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
            '<circle cx="125" cy="129" r="3" fill="#1e3a5f"/>'
        )
        deco = '<text x="170" y="82" font-size="16" fill="#3b82f6" font-weight="700" class="float-deco">Zzz</text>'
    else:
        status_txt, status_col = "Vui vẻ & Khỏe mạnh ✨", "#0284c7"
        face = (
            '<g class="blink">'
            '<circle cx="106" cy="115" r="4.5" fill="#1e3a5f"/>'
            '<circle cx="104.5" cy="113.5" r="1.5" fill="#ffffff"/>'
            '<circle cx="144" cy="115" r="4.5" fill="#1e3a5f"/>'
            '<circle cx="142.5" cy="113.5" r="1.5" fill="#ffffff"/>'
            '</g>'
            '<path d="M 118 124 Q 125 131 132 124" stroke="#1e3a5f" stroke-width="2.5" stroke-linecap="round" fill="none"/>'
        )
        deco = '<text x="172" y="82" font-size="16" class="float-deco">🩵</text>'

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
    @keyframes bounce {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-7px); }}
    }}
    @keyframes deco {{
      0%, 100% {{ transform: translateY(0px); opacity: 0.95; }}
      50% {{ transform: translateY(-8px); opacity: 0.45; }}
    }}
    @keyframes blink {{
      0%, 94%, 100% {{ transform: scaleY(1); }}
      97% {{ transform: scaleY(0.1); }}
    }}
  </style>

  <g clip-path="url(#pClip)">
    <rect width="850" height="205" fill="url(#pBg)"/>
    <rect x="0.75" y="0.75" width="848.5" height="203.5" rx="15.5" stroke="#bae6fd" stroke-width="1.5"/>

    <!-- Khung nhà nhỏ của Mochi bên trái -->
    <rect x="22" y="20" width="206" height="165" rx="14" fill="#ffffff" fill-opacity="0.75" stroke="#bae6fd" stroke-width="1.3"/>
    <ellipse cx="125" cy="158" rx="46" ry="9" fill="#bae6fd" opacity="0.65"/>

    <!-- Bé Mochi xanh pastel -->
    <g class="bounce">
      <!-- Tai mèo bo tròn -->
      <path d="M 86 92 L 94 70 L 112 84 Z" fill="#93c5fd" stroke="#60a5fa" stroke-width="1.5" stroke-linejoin="round"/>
      <path d="M 164 92 L 156 70 L 138 84 Z" fill="#93c5fd" stroke="#60a5fa" stroke-width="1.5" stroke-linejoin="round"/>
      <!-- Thân tròn mềm -->
      <path d="M 75 126 C 75 90 96 78 125 78 C 154 78 175 90 175 126 C 175 147 156 154 125 154 C 94 154 75 147 75 126 Z" fill="url(#bodyGrad)" stroke="#60a5fa" stroke-width="1.8"/>
      <!-- Điểm sáng bóng -->
      <ellipse cx="102" cy="94" rx="12" ry="5" transform="rotate(-18 102 94)" fill="#ffffff" opacity="0.6"/>
      <!-- Má hồng -->
      <ellipse cx="94" cy="124" rx="7" ry="4" fill="#fda4af" opacity="0.65"/>
      <ellipse cx="156" cy="124" rx="7" ry="4" fill="#fda4af" opacity="0.65"/>
      {face}
    </g>
    {deco}

    <!-- Bảng chỉ số bên phải -->
    <text x="256" y="46" class="p-title">{html.escape(pet["name"])}</text>
    <rect x="332" y="28" width="58" height="22" rx="11" fill="#ffffff" stroke="#93c5fd"/>
    <text x="361" y="43" text-anchor="middle" class="p-lv">Lv.{level}</text>

    <rect x="646" y="26" width="174" height="26" rx="13" fill="#ffffff" fill-opacity="0.88" stroke="#bae6fd"/>
    <text x="733" y="43" text-anchor="middle" class="p-badge">{html.escape(status_txt)}</text>

    <!-- Độ no -->
    <text x="256" y="80" class="p-stat">🍰 Độ no (Hunger)</text>
    <text x="786" y="80" text-anchor="end" class="p-val">{hunger}%</text>
    <rect x="256" y="88" width="{bar_w}" height="12" rx="6" fill="#ffffff" stroke="#bae6fd"/>
    <rect x="256" y="88" width="{hunger_w}" height="12" rx="6" fill="#38bdf8"/>

    <!-- Tâm trạng -->
    <text x="256" y="122" class="p-stat">🩵 Tâm trạng (Mood)</text>
    <text x="786" y="122" text-anchor="end" class="p-val">{mood}%</text>
    <rect x="256" y="130" width="{bar_w}" height="12" rx="6" fill="#ffffff" stroke="#bae6fd"/>
    <rect x="256" y="130" width="{mood_w}" height="12" rx="6" fill="#60a5fa"/>

    <!-- Thanh EXP mỏng -->
    <rect x="256" y="152" width="{bar_w}" height="5" rx="2.5" fill="#e2e8f0"/>
    <rect x="256" y="152" width="{xp_w}" height="5" rx="2.5" fill="#818cf8"/>

    <text x="256" y="180" class="p-log">⚡ {last_act} · Tổng lượt chăm: {pet.get("interactions", 1)}</text>
  </g>
</svg>
"""
    os.makedirs(os.path.dirname(PET_SVG), exist_ok=True)
    with open(PET_SVG, "w", encoding="utf-8") as f:
        f.write(svg)


# ---------------------------------------------------------
# 3. CỜ CARO 3x3 (TIC-TAC-TOE CỘNG ĐỒNG)
# ---------------------------------------------------------
def check_winner(board):
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if "" not in board:
        return "draw"
    return None


def pick_bot_move(board):
    empty = [i for i, v in enumerate(board) if v == ""]
    if not empty:
        return None
    # 1. Đánh thắng ngay nếu có cơ hội
    for i in empty:
        board[i] = "O"
        if check_winner(board) == "O":
            board[i] = ""
            return i
        board[i] = ""
    # 2. Chặn người chơi nếu sắp thắng
    for i in empty:
        board[i] = "X"
        if check_winner(board) == "X":
            board[i] = ""
            return i
        board[i] = ""
    # 3. Chọn ngẫu nhiên ô còn trống để khách có cơ hội thắng
    return random.choice(empty)


def handle_ttt_action(state, cmd, user):
    ttt = state["ttt"]
    if cmd == "reset":
        ttt["board"] = [""] * 9
        ttt["status"] = "playing"
        ttt["last_move"] = f"@{user} vừa mở ván mới — mời bạn đi trước (❌)!"
        return f"Đã tạo bàn cờ mới theo yêu cầu của @{user}! Quay lại trang profile để đánh nước đầu tiên nhé."

    if cmd.startswith("move:"):
        try:
            idx = int(cmd.split(":")[1])
        except ValueError:
            return "Ô cờ không hợp lệ."

        if ttt["status"] != "playing":
            return "Ván cờ này đã kết thúc! Bạn hãy bấm **Chơi ván mới** trên profile để reset bàn cờ nhé."
        if idx < 0 or idx > 8 or ttt["board"][idx] != "":
            return f"Ô số {idx + 1} đã được đánh rồi! Hãy chọn một ô trống khác nhé."

        ttt["board"][idx] = "X"
        result = check_winner(ttt["board"])
        if result == "X":
            ttt["status"] = "win_X"
            ttt["scores"]["players"] += 1
            ttt["last_move"] = f"🏆 @{user} đánh ô {idx + 1} và **CHIẾN THẮNG**!"
            return f"Chúc mừng @{user}! Bạn đã hạ gục Bot và ghi 1 điểm cho đội Khách 🎉"
        if result == "draw":
            ttt["status"] = "draw"
            ttt["scores"]["draws"] += 1
            ttt["last_move"] = f"🤝 @{user} đánh ô {idx + 1} — Ván đấu **HÒA**!"
            return f"Nước đi hay đấy @{user}! Ván này kết thúc với tỷ số hòa 🤝"

        bot_idx = pick_bot_move(ttt["board"])
        if bot_idx is not None:
            ttt["board"][bot_idx] = "O"
            bot_res = check_winner(ttt["board"])
            if bot_res == "O":
                ttt["status"] = "win_O"
                ttt["scores"]["bot"] += 1
                ttt["last_move"] = f"🤖 @{user} đi ô {idx + 1}, Bot đáp ô {bot_idx + 1} và **THẮNG**!"
                return f"Bot vừa lật kèo ở ô {bot_idx + 1} mất rồi @{user} ơi 😅 Bấm Chơi ván mới để phục thù nhé!"
            if bot_res == "draw":
                ttt["status"] = "draw"
                ttt["scores"]["draws"] += 1
                ttt["last_move"] = f"🤝 @{user} đi ô {idx + 1}, Bot đi ô {bot_idx + 1} — **HÒA**!"
                return f"Ván đấu hòa sau nước đi của @{user} và Bot 🤝"
            ttt["last_move"] = f"🎮 @{user} đánh ô {idx + 1} · Bot đáp ô {bot_idx + 1}"
            return f"Đã ghi nhận nước đi ở ô {idx + 1} của @{user}! Bot vừa đánh ô {bot_idx + 1}, mời quay lại profile xem bàn cờ."

    return "Lệnh cờ caro không hợp lệ."


def build_ttt_markdown(ttt):
    board = ttt["board"]
    status = ttt["status"]
    scores = ttt["scores"]

    def cell_md(i):
        v = board[i]
        if v == "X":
            return "❌"
        if v == "O":
            return "⭕"
        if status != "playing":
            return "⬜"
        url = (
            f"https://github.com/{REPO}/issues/new"
            f"?title=ttt:move:{i}"
            f"&body=B%E1%BA%A5m%20**Submit%20new%20issue**%20%C4%91%E1%BB%83%20%C4%91%C3%A1nh%20%C3%B4%20s%E1%BB%91%20{i + 1}%20nh%C3%A9!"
        )
        return f"[🩵]({url})"

    reset_url = (
        f"https://github.com/{REPO}/issues/new"
        f"?title=ttt:reset"
        f"&body=B%E1%BA%A5m%20**Submit%20new%20issue**%20%C4%91%E1%BB%83%20t%E1%BA%A1o%20v%C3%A1n%20m%E1%BB%9Bi!"
    )

    lines = [
        "<!-- TTT_START -->",
        '<div align="center">',
        "",
        f"> {ttt['last_move']}",
        "",
        "| | | |",
        " :---: | :---: | :---: ",
        f"| {cell_md(0)} | {cell_md(1)} | {cell_md(2)} |",
        f"| {cell_md(3)} | {cell_md(4)} | {cell_md(5)} |",
        f"| {cell_md(6)} | {cell_md(7)} | {cell_md(8)} |",
        "",
        f"🏆 **Khách:** `{scores['players']}` · 🤖 **Bot:** `{scores['bot']}` · 🤝 **Hòa:** `{scores['draws']}` · [🔄 Chơi ván mới]({reset_url})",
        "",
        "</div>",
        "<!-- TTT_END -->",
    ]
    return "\n".join(lines)


def update_readme_ttt(ttt):
    if not os.path.exists(README_PATH):
        return
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()
    new_block = build_ttt_markdown(ttt)
    pattern = r"<!-- TTT_START -->.*?<!-- TTT_END -->"
    if re.search(pattern, content, flags=re.DOTALL):
        updated = re.sub(pattern, new_block, content, flags=re.DOTALL)
        with open(README_PATH, "w", encoding="utf-8") as f:
            f.write(updated)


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
        elif title.startswith("ttt:"):
            reply = handle_ttt_action(state, title.split(":", 1)[1], user)
    else:
        decay_pet_if_needed(state["pet"])

    weather = fetch_weather(state.get("weather_cache", {"temp": 29, "humidity": 72, "code": 1}))
    state["weather_cache"] = weather

    render_weather_svg(weather)
    render_pet_svg(state["pet"])
    update_readme_ttt(state["ttt"])
    save_state(state)

    if args.reply_file and reply:
        with open(args.reply_file, "w", encoding="utf-8") as f:
            f.write(reply)


if __name__ == "__main__":
    main()
