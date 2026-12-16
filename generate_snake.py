import random
import sys
from collections import deque

COLS = 44
ROWS = 7
CELL = 18
SIZE = 14
PAD = 22
WIDTH = COLS * CELL + PAD * 2 - (CELL - SIZE)
HEIGHT = ROWS * CELL + PAD * 2 - (CELL - SIZE)

INIT_LEN = 4
NUM_FOODS = 12
STEP_SEC = 0.11

BODY_COLORS = ["#93c5fd", "#7dd3fc", "#60a5fa", "#38bdf8"]


def bfs_path(start, target, blocked, dirs):
    q = deque([(start, [])])
    visited = {start}
    while q:
        (x, y), path = q.popleft()
        if (x, y) == target:
            return path
        for dx, dy in dirs:
            nx, ny = x + dx, y + dy
            nxt = (nx, ny)
            if 0 <= nx < COLS and 0 <= ny < ROWS and nxt not in visited:
                if nxt not in blocked or nxt == target:
                    visited.add(nxt)
                    q.append((nxt, path + [nxt]))
    return None


def manhattan_path(start, target):
    x, y = start
    tx, ty = target
    path = []
    while x != tx:
        x += 1 if tx > x else -1
        path.append((x, y))
    while y != ty:
        y += 1 if ty > y else -1
        path.append((x, y))
    return path


def simulate():
    snake = [(5, 3), (4, 3), (3, 3), (2, 3)]
    frames = [list(snake)]
    foods = []

    for _ in range(NUM_FOODS):
        hx, hy = snake[0]
        occupied = set(snake)
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        random.shuffle(dirs)

        chosen_food = None
        chosen_path = None

        for attempt in range(40):
            fx = random.randint(0, COLS - 1)
            fy = random.randint(0, ROWS - 1)
            if (fx, fy) in occupied:
                continue
            if attempt < 25 and abs(fx - hx) + abs(fy - hy) < 7:
                continue
            path = bfs_path(snake[0], (fx, fy), set(snake[:-1]), dirs)
            if path:
                chosen_food = (fx, fy)
                chosen_path = path
                break

        if not chosen_food:
            free = [(x, y) for x in range(COLS) for y in range(ROWS) if (x, y) not in occupied]
            chosen_food = random.choice(free)
            chosen_path = manhattan_path(snake[0], chosen_food)

        start_frame = len(frames) - 1
        for step in chosen_path:
            if step == chosen_food:
                snake = [step] + snake
            else:
                snake = [step] + snake[:-1]
            frames.append(list(snake))

        end_frame = len(frames) - 1
        foods.append({"pos": chosen_food, "start": start_frame, "end": end_frame})

    # Dừng nhẹ 4 nhịp sau khi ăn hết mồi trước khi lặp lại
    for _ in range(4):
        frames.append(list(snake))

    return frames, foods


def build_svg(frames, foods):
    total = len(frames)
    duration = round(total * STEP_SEC, 2)
    max_len = len(frames[-1])

    css_rules = []

    # Keyframes cho từng đốt của con rắn
    for s in range(max_len):
        kf = []
        prev_state = None
        for t, frame in enumerate(frames):
            if s < len(frame):
                x, y = frame[s]
                vis = 1
            else:
                x, y = frame[-1]
                vis = 0
            px = PAD + x * CELL
            py = PAD + y * CELL
            state = (px, py, vis)
            if state != prev_state or t == 0:
                pct = (t / total) * 100
                kf.append(f"{pct:.3f}%{{transform:translate({px}px,{py}px);opacity:{vis}}}")
                prev_state = state
        px, py, vis = prev_state
        kf.append(f"100%{{transform:translate({px}px,{py}px);opacity:{vis}}}")
        css_rules.append(f"@keyframes s{s}{{{' '.join(kf)}}}")
        css_rules.append(f".s{s}{{animation:s{s} {duration}s step-end infinite;}}")

    # Keyframes xuất hiện/biến mất cho từng viên mồi random
    for i, food in enumerate(foods):
        s_pct = (food["start"] / total) * 100
        e_pct = (food["end"] / total) * 100
        if food["start"] == 0:
            kf = f"0%{{opacity:1}} {e_pct:.3f}%{{opacity:0}} 100%{{opacity:0}}"
        else:
            kf = f"0%{{opacity:0}} {s_pct:.3f}%{{opacity:1}} {e_pct:.3f}%{{opacity:0}} 100%{{opacity:0}}"
        css_rules.append(f"@keyframes f{i}{{{kf}}}")
        css_rules.append(f".f{i}{{animation:f{i} {duration}s step-end infinite;}}")

    # Vẽ nền lưới
    grid_rects = []
    for y in range(ROWS):
        for x in range(COLS):
            gx = PAD + x * CELL
            gy = PAD + y * CELL
            grid_rects.append(
                f'<rect x="{gx}" y="{gy}" width="{SIZE}" height="{SIZE}" rx="3" fill="#161b22"/>'
            )

    # Vẽ các viên mồi màu hồng pastel có quầng sáng nhẹ
    food_elems = []
    for i, food in enumerate(foods):
        fx, fy = food["pos"]
        cx = PAD + fx * CELL + SIZE / 2
        cy = PAD + fy * CELL + SIZE / 2
        food_elems.append(
            f'<g class="f{i}">'
            f'<circle cx="{cx}" cy="{cy}" r="8.5" fill="#fda4af" opacity="0.25"/>'
            f'<circle cx="{cx}" cy="{cy}" r="4.8" fill="#fda4af"/>'
            f'<circle cx="{cx - 1.4}" cy="{cy - 1.4}" r="1.4" fill="#fff1f2"/>'
            f"</g>"
        )

    # Vẽ thân rắn (vẽ từ đuôi lên đầu để đầu luôn nằm trên)
    snake_elems = []
    for s in reversed(range(max_len)):
        if s == 0:
            snake_elems.append(
                f'<rect class="s0" x="0" y="0" width="{SIZE}" height="{SIZE}" rx="4.5" fill="#bae6fd"/>'
            )
        else:
            color = BODY_COLORS[min(len(BODY_COLORS) - 1, (s - 1) // 3)]
            shrink = 2 if s >= max_len - 2 else 1
            w = SIZE - shrink * 2
            snake_elems.append(
                f'<rect class="s{s}" x="{shrink}" y="{shrink}" width="{w}" height="{w}" rx="3.5" fill="{color}"/>'
            )

    svg = f"""<svg width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    {"".join(css_rules)}
  </style>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" fill="#0d1117" stroke="#1e3a5f" stroke-width="1"/>
  {"".join(grid_rects)}
  {"".join(food_elems)}
  {"".join(snake_elems)}
</svg>
"""
    return svg


if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "snake.svg"
    frames, foods = simulate()
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(build_svg(frames, foods))
