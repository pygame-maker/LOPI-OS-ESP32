from machine import Pin, SPI
import framebuf
import time
import random
import gc
import json

# --- АППАРАТНЫЙ SPI ДЛЯ КЛАССИЧЕСКОЙ ESP32 DEVKIT (160x128) ---
spi = SPI(2, baudrate=40000000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(23))
cs = Pin(5, Pin.OUT)
dc = Pin(16, Pin.OUT)   # RS
rst = Pin(17, Pin.OUT)

WIDTH, HEIGHT = 160, 128
buf = bytearray(WIDTH * HEIGHT * 2)
fb = framebuf.FrameBuffer(buf, WIDTH, HEIGHT, framebuf.RGB565)

def cmd(c):
    cs(0); dc(0); spi.write(bytearray([c])); cs(1)

def dat(d):
    cs(0); dc(1); spi.write(bytearray(d)); cs(1)

def rgb(r, g, b):
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)

def init_display():
    rst(1); time.sleep_ms(50)
    rst(0); time.sleep_ms(50)
    rst(1); time.sleep_ms(150)
    cmd(0x01); time.sleep_ms(150)
    cmd(0x11); time.sleep_ms(250)
    cmd(0xB1); dat([0x01, 0x2C, 0x2D])
    cmd(0xB2); dat([0x01, 0x2C, 0x2D])
    cmd(0xB3); dat([0x01, 0x2C, 0x2D, 0x01, 0x2C, 0x2D])
    cmd(0xB4); dat([0x07])
    cmd(0xC0); dat([0xA2, 0x02, 0x84])
    cmd(0xC1); dat([0xC5])
    cmd(0xC2); dat([0x0A, 0x00])
    cmd(0x3A); dat([0x05])
    cmd(0x36); dat([0xA8])
    cmd(0x20)
    cmd(0x29); time.sleep_ms(100)

def show():
    cmd(0x2A); dat([0x00, 0x00, 0x00, WIDTH - 1])
    cmd(0x2B); dat([0x00, 0x00, 0x00, HEIGHT - 1])
    cmd(0x2C)
    cs(0); dc(1)
    spi.write(buf)
    cs(1)

# --- ПАЛИТРА ЦВЕТОВ ---
BLACK   = rgb(0, 0, 0)
WHITE   = rgb(255, 255, 255)
GREEN   = rgb(0, 230, 0)
DGREEN  = rgb(0, 110, 0)
RED     = rgb(240, 20, 20)
ORANGE  = rgb(255, 140, 0)
BLUE    = rgb(20, 80, 255)
DBLUE   = rgb(10, 25, 90)
SKY     = rgb(25, 60, 140)
YELLOW  = rgb(255, 230, 0)
CYAN    = rgb(0, 230, 255)
PURPLE  = rgb(190, 40, 255)
GREY    = rgb(110, 110, 110)

init_display()

# --- КНОПКИ ДЛЯ КЛАССИЧЕСКОЙ ESP32 DEVKIT ---
btn_up   = Pin(32, Pin.IN, Pin.PULL_UP)
btn_down = Pin(33, Pin.IN, Pin.PULL_UP)
btn_a    = Pin(25, Pin.IN, Pin.PULL_UP)
btn_b    = Pin(26, Pin.IN, Pin.PULL_UP)

# --- ВСТРОЕННЫЙ РУССКИЙ ПИКСЕЛЬНЫЙ ШРИФТ ---
RU_FONT = {
    'А':(0x0E,0x11,0x11,0x1F,0x11,0x11,0x11),'Б':(0x1F,0x10,0x10,0x1E,0x11,0x11,0x1E),
    'В':(0x1E,0x11,0x11,0x1E,0x11,0x11,0x1E),'Г':(0x1F,0x10,0x10,0x10,0x10,0x10,0x10),
    'Д':(0x06,0x0A,0x0A,0x0A,0x0A,0x1F,0x11),'Е':(0x1F,0x10,0x10,0x1E,0x10,0x10,0x1F),
    'Ё':(0x15,0x00,0x1F,0x10,0x1E,0x10,0x1F),'Ж':(0x15,0x15,0x0E,0x04,0x0E,0x15,0x15),
    'З':(0x0E,0x11,0x01,0x06,0x01,0x11,0x0E),'И':(0x11,0x11,0x13,0x15,0x19,0x11,0x11),
    'Й':(0x0E,0x00,0x11,0x13,0x15,0x19,0x11),'К':(0x11,0x12,0x14,0x18,0x14,0x12,0x11),
    'Л':(0x07,0x09,0x09,0x09,0x09,0x09,0x11),'М':(0x11,0x1B,0x15,0x15,0x11,0x11,0x11),
    'Н':(0x11,0x11,0x11,0x1F,0x11,0x11,0x11),'О':(0x0E,0x11,0x11,0x11,0x11,0x11,0x0E),
    'П':(0x1F,0x11,0x11,0x11,0x11,0x11,0x11),'Р':(0x1E,0x11,0x11,0x1E,0x10,0x10,0x10),
    'С':(0x0E,0x11,0x10,0x10,0x10,0x11,0x0E),'Т':(0x1F,0x04,0x04,0x04,0x04,0x04,0x04),
    'У':(0x11,0x11,0x11,0x0F,0x01,0x11,0x0E),'Ф':(0x04,0x0E,0x15,0x15,0x15,0x0E,0x04),
    'Х':(0x11,0x11,0x0A,0x04,0x0A,0x11,0x11),'Ц':(0x11,0x11,0x11,0x11,0x11,0x1F,0x01),
    'Ч':(0x11,0x11,0x11,0x0F,0x01,0x01,0x01),'Ш':(0x15,0x15,0x15,0x15,0x15,0x15,0x1F),
    'Щ':(0x15,0x15,0x15,0x15,0x15,0x1F,0x01),'Ъ':(0x18,0x08,0x08,0x0E,0x09,0x09,0x0E),
    'Ы':(0x11,0x11,0x11,0x1D,0x13,0x13,0x1D),'Ь':(0x10,0x10,0x10,0x1E,0x11,0x11,0x1E),
    'Э':(0x0E,0x11,0x01,0x07,0x01,0x11,0x0E),'Ю':(0x12,0x15,0x15,0x1D,0x15,0x15,0x12),
    'Я':(0x0F,0x11,0x11,0x0F,0x05,0x09,0x11)
}

def draw_txt(text, x, y, col):
    cx = x
    for ch in text.upper():
        if ch in RU_FONT:
            glyph = RU_FONT[ch]
            for r in range(7):
                row_bits = glyph[r]
                for c in range(5):
                    if row_bits & (1 << (4 - c)):
                        fb.pixel(cx + c, y + r, col)
            cx += 6
        else:
            fb.text(ch, cx, y, col)
            cx += 8

# --- ЭНЕРГОНЕЗАВИСИМАЯ ПАМЯТЬ V5.0 (21 ИГРА + ЗАМЕТКА + ТАМАГОЧИ) ---
DATA_FILE = "lopi_v5.json"
DEFAULT_DATA = {
    "lang": 0,
    "theme": 0,
    "diff": 1,
    "rec": [0] * 21,
    "note": "LOPI OS V5.0!",
    "pet": {"stg": 0, "xp": 0, "hun": 4, "hap": 4, "slp": 0, "poo": 0}
}

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            d = json.load(f)
            if len(d.get("rec", [])) < 21:
                d["rec"] = (d.get("rec", []) + [0] * 21)[:21]
            if "note" not in d:
                d["note"] = "LOPI OS V5.0!"
            if "pet" not in d:
                d["pet"] = DEFAULT_DATA["pet"].copy()
            return d
    except Exception:
        return DEFAULT_DATA.copy()

def save_data():
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(cfg, f)
    except Exception:
        pass

cfg = load_data()

def get_accent():
    return [CYAN, GREEN, ORANGE, PURPLE][cfg["theme"]]

def get_bg_box():
    return [DBLUE, DGREEN, rgb(80, 20, 0), rgb(55, 10, 80)][cfg["theme"]]

def tr(ru_s, en_s):
    return ru_s if cfg["lang"] == 0 else en_s

def diff_delay():
    return [24, 17, 11][cfg["diff"]]

# --- СПРАЙТЫ ---
def draw_dino(x, y, step):
    fb.fill_rect(x + 5, y, 7, 6, GREEN)
    fb.pixel(x + 9, y + 1, BLACK)
    fb.hline(x + 8, y + 4, 4, BLACK)
    fb.fill_rect(x + 2, y + 6, 7, 7, GREEN)
    fb.fill_rect(x + 3, y + 7, 4, 4, DGREEN)
    fb.fill_rect(x, y + 7, 2, 4, GREEN)
    fb.hline(x + 9, y + 8, 2, GREEN)
    if step % 2 == 0:
        fb.fill_rect(x + 3, y + 13, 2, 3, GREEN)
        fb.fill_rect(x + 7, y + 13, 2, 2, DGREEN)
    else:
        fb.fill_rect(x + 3, y + 13, 2, 2, DGREEN)
        fb.fill_rect(x + 7, y + 13, 2, 3, GREEN)

def draw_cactus(x, y):
    fb.fill_rect(x + 3, y, 3, 14, GREEN)
    fb.fill_rect(x, y + 4, 2, 5, DGREEN)
    fb.hline(x + 1, y + 8, 2, DGREEN)
    fb.fill_rect(x + 7, y + 3, 2, 5, DGREEN)
    fb.hline(x + 6, y + 7, 2, DGREEN)
    fb.pixel(x + 2, y + 2, WHITE)
    fb.pixel(x + 6, y + 5, WHITE)

def draw_ship_lopi(x, y, tick):
    fl = 4 + (tick % 3) * 2
    fb.fill_rect(x - fl, y + 2, fl, 4, ORANGE)
    fb.fill_rect(x + 2, y - 2, 5, 12, BLUE)
    fb.fill_rect(x, y, 14, 8, CYAN)
    fb.fill_rect(x + 14, y + 2, 4, 4, WHITE)
    fb.fill_rect(x + 7, y + 2, 5, 3, DBLUE)

def draw_meteor(x, y):
    fb.fill_rect(x + 1, y, 8, 10, RED)
    fb.fill_rect(x, y + 1, 10, 8, RED)
    fb.fill_rect(x + 2, y + 2, 3, 3, ORANGE)
    fb.fill_rect(x + 6, y + 6, 2, 2, YELLOW)

def draw_fuel_can(x, y):
    fb.fill_rect(x, y, 9, 9, YELLOW)
    fb.rect(x, y, 9, 9, ORANGE)
    fb.vline(x + 4, y + 2, 5, RED)
    fb.hline(x + 2, y + 4, 5, RED)

def draw_bird(x, y, flap):
    fb.fill_rect(x, y, 10, 8, YELLOW)
    fb.fill_rect(x + 6, y + 1, 3, 3, WHITE)
    fb.pixel(x + 8, y + 2, BLACK)
    fb.fill_rect(x + 10, y + 4, 3, 2, RED)
    fb.fill_rect(x + 2, y - 2 if flap else y + 4, 4, 3, ORANGE)

def draw_car(x, y, body_col, glass_col):
    fb.fill_rect(x + 2, y - 2, 4, 2, GREY)
    fb.fill_rect(x + 14, y - 2, 4, 2, GREY)
    fb.fill_rect(x + 2, y + 10, 4, 2, GREY)
    fb.fill_rect(x + 14, y + 10, 4, 2, GREY)
    fb.fill_rect(x, y, 20, 10, body_col)
    fb.fill_rect(x + 11, y + 2, 5, 6, glass_col)
    fb.fill_rect(x + 2, y + 2, 4, 6, glass_col)

def game_over_screen(title_ru, title_en, score, game_id=-1, lower_is_better=False):
    is_new = False
    if game_id >= 0 and score > 0:
        old = cfg["rec"][game_id]
        if lower_is_better:
            if old == 0 or score < old:
                cfg["rec"][game_id] = score
                is_new = True
        else:
            if score > old:
                cfg["rec"][game_id] = score
                is_new = True
        if is_new:
            save_data()

    fb.fill_rect(12, 30, 136, 66, get_bg_box())
    fb.rect(12, 30, 136, 66, get_accent())
    draw_txt(tr(title_ru, title_en), 28, 38, RED)
    draw_txt(f"{tr('СЧЕТ', 'SCORE')}: {score}", 28, 56, WHITE)
    if is_new:
        draw_txt(tr("НОВЫЙ РЕКОРД!", "NEW RECORD!"), 24, 74, YELLOW)
    elif game_id >= 0:
        draw_txt(f"{tr('РЕКОРД', 'BEST')}: {cfg['rec'][game_id]}", 28, 74, CYAN)
    show()
    time.sleep(1.5)

# ==================== ИГРЫ (1-5) ====================

# 1. ПОНГ
def play_pong():
    bx, by, dx, dy = 80.0, 64.0, 2.4, 1.4
    py, ay, sp, sa = 48.0, 48.0, 0, 0
    ai_spd = [1.2, 1.6, 2.2][cfg["diff"]]
    while True:
        if btn_b.value() == 0:
            if sp > cfg["rec"][0]:
                cfg["rec"][0] = sp
                save_data()
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and py > 15:
            py -= 4.0
        if btn_down.value() == 0 and py < 98:
            py += 4.0
        if dx > 0 and bx > 65:
            if ay + 14 < by - 2 and ay < 98:
                ay += ai_spd
            elif ay + 14 > by + 2 and ay > 15:
                ay -= ai_spd
        bx += dx
        by += dy
        if by <= 15 or by >= 122:
            dy = -dy
        if bx <= 10 and py - 2 <= by <= py + 28:
            dx = abs(dx)
            dy = ((by - (py + 14)) / 14.0) * 2.8
        if bx >= 146 and ay - 2 <= by <= ay + 28:
            dx = -abs(dx)
        if bx < 0:
            sa += 1
            bx, by, dx = 80.0, 64.0, 2.4
            time.sleep_ms(250)
        if bx > 160:
            sp += 1
            bx, by, dx = 80.0, 64.0, -2.4
            time.sleep_ms(250)
        fb.fill(BLACK)
        fb.rect(0, 14, 160, 114, get_bg_box())
        for dash in range(18, 124, 8):
            fb.vline(80, dash, 4, GREY)
        draw_txt(f"{tr('ВЫ', 'YOU')} {sp}:{sa} {tr('БОТ', 'CPU')}", 34, 3, get_accent())
        fb.fill_rect(5, int(py), 4, 28, GREEN)
        fb.fill_rect(151, int(ay), 4, 28, RED)
        fb.fill_rect(int(bx), int(by), 5, 5, YELLOW)
        show()
        time.sleep_ms(diff_delay())

# 2. ДИНОЗАВРИК
def play_dino():
    dy, vy, jump, cx, score, tick = 90.0, 0.0, False, 160.0, 0, 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if (btn_a.value() == 0 or btn_up.value() == 0) and not jump:
            vy = -6.5
            jump = True
        if jump:
            dy += vy
            vy += 0.42
            if dy >= 90:
                dy = 90.0
                jump = False
        cx -= 3.5
        if cx < -10:
            cx = 160 + random.randint(0, 40)
            score += 1
        if 14 < cx < 29 and dy > 78:
            game_over_screen("ПРОИГРЫШ", "GAME OVER", score, 1)
            return
        tick += 1
        fb.fill(BLACK)
        fb.hline(0, 106, 160, YELLOW)
        draw_txt(f"{tr('ОЧКИ', 'SCORE')}: {score}", 70, 5, YELLOW)
        draw_dino(18, int(dy), tick // 3)
        draw_cactus(int(cx), 92)
        show()
        time.sleep_ms(diff_delay())

# 3. ЗМЕЙКА
def play_snake():
    snake = [(15, 16), (14, 16), (13, 16)]
    dirs = [(1, 0), (0, 1), (-1, 0), (0, -1)]
    d_idx, score, food = 0, 0, (25, 16)
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            d_idx = (d_idx - 1) % 4
            time.sleep_ms(90)
        elif btn_down.value() == 0:
            d_idx = (d_idx + 1) % 4
            time.sleep_ms(90)
        new_head = ((snake[0][0] + dirs[d_idx][0]) % 40, (snake[0][1] + dirs[d_idx][1]) % 32)
        if new_head in snake:
            game_over_screen("ВРЕЗАЛСЯ", "GAME OVER", score, 2)
            return
        snake.insert(0, new_head)
        if new_head == food:
            score += 1
            food = (random.randint(2, 37), random.randint(4, 29))
        else:
            snake.pop()
        fb.fill(BLACK)
        fb.rect(0, 11, 160, 117, DGREEN)
        draw_txt(f"{tr('СЧЕТ', 'SCORE')}: {score}", 4, 2, YELLOW)
        fb.fill_rect(food[0]*4, food[1]*4, 4, 4, RED)
        for i, seg in enumerate(snake):
            fb.fill_rect(seg[0]*4, seg[1]*4, 4, 4, YELLOW if i == 0 else GREEN)
        show()
        time.sleep_ms(diff_delay() * 4)

# 4. КОРАБЛЬ LOPI
def play_lopi():
    ship_y, fuel, days, tick = 60, 100, 0, 0
    obs = [[160, random.randint(20, 108), 0], [220, random.randint(20, 108), 1], [280, random.randint(20, 108), 0]]
    stars = [[random.randint(0, 159), random.randint(16, 125), random.randint(1, 3)] for _ in range(16)]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and ship_y > 18:
            ship_y -= 3
        if btn_down.value() == 0 and ship_y < 112:
            ship_y += 3
        tick += 1
        if tick % 12 == 0:
            fuel -= 1
        if tick % 40 == 0:
            days += 1
        fb.fill(BLACK)
        for st in stars:
            st[0] -= st[2]
            if st[0] < 0:
                st[0] = 159
                st[1] = random.randint(16, 125)
            fb.pixel(st[0], st[1], WHITE if st[2] == 3 else GREY)
        fb.fill_rect(0, 0, 160, 13, get_bg_box())
        fb.fill_rect(5, 4, int(fuel * 0.8), 5, GREEN if fuel > 30 else RED)
        draw_txt(f"{tr('ДНИ', 'DAY')}:{days}", 92, 3, YELLOW)
        draw_ship_lopi(14, ship_y, tick)
        for o in obs:
            o[0] -= 3
            if o[0] < -12:
                o[0] = 160 + random.randint(0, 40)
                o[1] = random.randint(18, 110)
                o[2] = 1 if random.randint(1, 4) == 1 else 0
            if o[2] == 0:
                draw_meteor(o[0], o[1])
            else:
                draw_fuel_can(o[0], o[1])
            if 8 < o[0] < 29 and abs(o[1] - ship_y) < 9:
                if o[2] == 0:
                    game_over_screen("ВЗРЫВ!", "BOOM!", days, 3)
                    return
                else:
                    fuel = min(100, fuel + 25)
                    o[0] = -20
        if fuel <= 0:
            game_over_screen("НЕТ ТОПЛИВА", "NO FUEL", days, 3)
            return
        show()
        time.sleep_ms(diff_delay())

# 5. ФЛЭППИ-ПТИЧКА
def play_flappy():
    by, vy, px, gap_y, score, was_p = 50.0, 0.0, 160.0, 40, 0, False
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        p = (btn_a.value() == 0 or btn_up.value() == 0)
        if p and not was_p:
            vy = -3.2
        was_p = p
        vy = min(3.8, vy + 0.22)
        by += vy
        px -= 2.2
        if px < -18:
            px = 160.0
            gap_y = random.randint(20, 72)
            score += 1
        ix, iy = int(px), int(by)
        if iy < 0 or iy > 114 or (16 < ix < 36 and not (gap_y <= iy <= gap_y + 34)):
            game_over_screen("УПАЛ!", "CRASH!", score, 4)
            return
        fb.fill(SKY)
        fb.fill_rect(0, 122, 160, 6, GREEN)
        fb.fill_rect(ix, 0, 14, gap_y, GREEN)
        fb.fill_rect(ix - 2, gap_y - 5, 18, 5, DGREEN)
        fb.fill_rect(ix, gap_y + 42, 14, 122 - (gap_y + 42), GREEN)
        fb.fill_rect(ix - 2, gap_y + 42, 18, 5, DGREEN)
        draw_bird(26, iy, vy < 0)
        fb.text(str(score), 75, 6, WHITE)
        show()
        time.sleep_ms(diff_delay())
# 6. АРКАНОИД
def play_breakout():
    pad_x, bx, by, dx, dy, score = 64, 80.0, 80.0, 2.0, -2.0, 0
    colors = [RED, ORANGE, YELLOW, GREEN]
    bricks = [[c * 20 + 1, r * 7 + 16, colors[r]] for r in range(4) for c in range(8)]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and pad_x > 2:
            pad_x -= 4
        if btn_down.value() == 0 and pad_x < 128:
            pad_x += 4
        bx += dx
        by += dy
        if bx <= 2 or bx >= 154:
            dx = -dx
        if by <= 14:
            dy = -dy
        if by >= 114 and pad_x - 3 <= bx <= pad_x + 30:
            dy = -abs(dy)
        if by > 125:
            game_over_screen("ПРОИГРЫШ", "LOST!", score, 5)
            return
        fb.fill(BLACK)
        fb.hline(0, 13, 160, get_accent())
        draw_txt(f"{tr('СЧЕТ', 'SCORE')}: {score}", 4, 3, WHITE)
        alive = 0
        for b in bricks:
            if b[2] is not None:
                alive += 1
                if b[0] <= bx <= b[0] + 18 and b[1] <= by <= b[1] + 5:
                    b[2] = None
                    dy = -dy
                    score += 10
                else:
                    fb.fill_rect(b[0], b[1], 18, 5, b[2])
        if alive == 0:
            game_over_screen("ПОБЕДА!", "YOU WIN!", score, 5)
            return
        fb.fill_rect(pad_x, 118, 30, 4, get_accent())
        fb.fill_rect(int(bx), int(by), 4, 4, YELLOW)
        show()
        time.sleep_ms(diff_delay())

# 7. ГОНКИ
def play_racing():
    lanes = [24, 58, 92]
    p_lane, ex, e_lane, score, speed, tick = 1, 160, random.randint(0, 2), 0, 3.0, 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and p_lane > 0:
            p_lane -= 1
            time.sleep_ms(130)
        elif btn_down.value() == 0 and p_lane < 2:
            p_lane += 1
            time.sleep_ms(130)
        ex -= speed
        tick += 1
        if ex < -22:
            ex = 160
            e_lane = random.randint(0, 2)
            score += 1
            speed = min(6.5, speed + 0.15)
        if 12 < ex < 34 and p_lane == e_lane:
            game_over_screen("АВАРИЯ!", "CRASH!", score, 6)
            return
        fb.fill(BLACK)
        fb.fill_rect(0, 14, 160, 3, RED)
        fb.fill_rect(0, 114, 160, 3, RED)
        for ly in (46, 80):
            for d in range(0, 160, 20):
                fb.hline((d - (tick * int(speed)) % 20), ly, 10, WHITE)
        draw_txt(f"{tr('СЧЕТ', 'SCORE')}: {score}", 4, 3, YELLOW)
        draw_car(16, lanes[p_lane], RED, CYAN)
        draw_car(int(ex), lanes[e_lane], BLUE, WHITE)
        show()
        time.sleep_ms(diff_delay())

# 8. МЕТЕОРИТНЫЙ ДОЖДЬ
def play_dodge():
    px, score = 74, 0
    rocks = [[random.randint(4, 148), random.randint(-100, -10)] for _ in range(5)]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and px > 4:
            px -= 4
        if btn_down.value() == 0 and px < 144:
            px += 4
        fb.fill(BLACK)
        draw_txt(f"{tr('СЧЕТ', 'SCORE')}: {score}", 4, 3, YELLOW)
        fb.fill_rect(px, 114, 12, 8, CYAN)
        fb.fill_rect(px + 4, 110, 4, 4, WHITE)
        for r in rocks:
            r[1] += 3
            if r[1] > 128:
                r[1] = random.randint(-30, -5)
                r[0] = random.randint(4, 148)
                score += 1
            draw_meteor(r[0], r[1])
            if abs(r[0] - px) < 10 and r[1] > 104:
                game_over_screen("УДАР!", "HIT!", score, 7)
                return
        show()
        time.sleep_ms(diff_delay())

# 9. ЛОВЕЦ МОНЕТ
def play_catch():
    px, cx, cy, score, miss = 70, random.randint(10, 145), 14.0, 0, 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0 and px > 4:
            px -= 5
        if btn_down.value() == 0 and px < 132:
            px += 5
        cy += 2.8
        if cy > 110 and px - 6 <= cx <= px + 24:
            score += 1
            cy = 14.0
            cx = random.randint(10, 145)
        elif cy > 126:
            miss += 1
            cy = 14.0
            cx = random.randint(10, 145)
        if miss >= 3:
            game_over_screen("КОНЕЦ!", "GAME OVER", score, 8)
            return
        fb.fill(BLACK)
        draw_txt(f"{tr('СЧЕТ', 'SC')}:{score} {tr('МИМО', 'MISS')}:{miss}/3", 4, 3, WHITE)
        fb.fill_rect(px, 116, 24, 6, ORANGE)
        fb.rect(px, 116, 24, 6, YELLOW)
        fb.fill_rect(cx, int(cy), 7, 7, YELLOW)
        fb.rect(cx + 2, int(cy) + 2, 3, 3, ORANGE)
        show()
        time.sleep_ms(diff_delay())

# 10. ХАКЕР (ВЗЛОМ СЕРВЕРА)
def play_hacker():
    lvl, lives, score = 1, 3, 0
    pos, spd, t_left = 10.0, 2.8, 100
    target_x = random.randint(35, 105)
    target_w = 28

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            spd = 1.8 if spd > 0 else -1.8
        elif btn_down.value() == 0:
            spd = 3.5 if spd > 0 else -3.5

        pos += spd
        if pos <= 10 or pos >= 146:
            spd = -spd

        t_left -= 0.4
        if t_left <= 0:
            game_over_screen("ТРЕВОГА!", "ALARM!", score, 9)
            return

        if btn_a.value() == 0:
            time.sleep_ms(180)
            if target_x <= pos <= target_x + target_w:
                score += lvl * 50
                lvl += 1
                t_left = 100
                target_x = random.randint(25, 115)
                target_w = max(12, 30 - lvl * 3)
                spd = (2.5 + lvl * 0.4) * (1 if spd > 0 else -1)
                fb.fill(DGREEN)
                draw_txt(tr("ДОСТУП ОТКРЫТ!", "ACCESS GRANTED!"), 20, 58, YELLOW)
                show()
                time.sleep_ms(500)
            else:
                lives -= 1
                t_left -= 15
                fb.fill(RED)
                draw_txt(tr("ОШИБКА КОДА!", "ACCESS DENIED!"), 24, 58, WHITE)
                show()
                time.sleep_ms(400)
                if lives <= 0:
                    game_over_screen("БЛОКИРОВКА", "LOCKED OUT", score, 9)
                    return

        fb.fill(BLACK)
        fb.rect(4, 4, 152, 120, DGREEN)
        draw_txt(f"{tr('УР', 'LVL')}:{lvl}  {tr('ЖИЗН', 'HP')}:{lives}", 10, 10, GREEN)
        draw_txt(f"{tr('СЧЕТ', 'SC')}:{score}", 10, 24, YELLOW)
        fb.rect(10, 38, 140, 6, GREY)
        fb.fill_rect(11, 39, max(0, int(t_left * 1.38)), 4, RED if t_left < 30 else CYAN)
        fb.rect(10, 62, 140, 18, WHITE)
        fb.fill_rect(target_x, 63, target_w, 16, YELLOW)
        fb.fill_rect(int(pos) - 1, 58, 3, 26, GREEN)
        draw_txt(tr("[A] ВЗЛОМАТЬ", "[A] HACK NOW"), 32, 98, CYAN)
        show()
        time.sleep_ms(diff_delay())

# 11. ХОЛОДИЛЬНИК БРАТЬЕВ ПИЛОТОВ
def play_fridge():
    grid = [[0] * 4 for _ in range(4)]
    for _ in range(6):
        rr, cc = random.randint(0, 3), random.randint(0, 3)
        for i in range(4):
            grid[rr][i] ^= 1
            grid[i][cc] ^= 1
        grid[rr][cc] ^= 1

    cur, moves = 0, 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            cur = (cur - 1) % 16
            time.sleep_ms(140)
        elif btn_down.value() == 0:
            cur = (cur + 1) % 16
            time.sleep_ms(140)
        if btn_a.value() == 0:
            r, c = cur // 4, cur % 4
            for i in range(4):
                grid[r][i] ^= 1
                grid[i][c] ^= 1
            grid[r][c] ^= 1
            moves += 1
            time.sleep_ms(180)

        fb.fill(BLACK)
        fb.fill_rect(26, 16, 108, 108, get_bg_box())
        fb.rect(26, 16, 108, 108, get_accent())
        draw_txt(f"{tr('ХОЛОДИЛЬНИК', 'FRIDGE')}  {tr('ХОД', 'MV')}:{moves}", 12, 4, YELLOW)

        opened = 0
        for idx_v in range(16):
            r, c = idx_v // 4, idx_v % 4
            vx, vy = 42 + c * 24, 30 + r * 24
            state = grid[r][c]
            if state == 0:
                opened += 1
            if idx_v == cur:
                fb.rect(vx - 9, vy - 9, 19, 19, YELLOW)
            fb.rect(vx - 6, vy - 6, 13, 13, GREEN if state == 0 else RED)
            if state == 0:
                fb.fill_rect(vx - 4, vy - 1, 9, 3, WHITE)
            else:
                fb.fill_rect(vx - 1, vy - 4, 3, 9, ORANGE)
        show()

        if opened == 16:
            time.sleep_ms(400)
            game_over_screen("ОТКРЫТО!", "UNLOCKED!", moves, 10, True)
            return
        time.sleep_ms(20)

# 12. САПЁР
def play_mines():
    W, H, MINES = 8, 5, 6
    mines = [[0] * W for _ in range(H)]
    state = [[0] * W for _ in range(H)]
    placed = 0
    while placed < MINES:
        rx, ry = random.randint(0, W - 1), random.randint(0, H - 1)
        if mines[ry][rx] == 0:
            mines[ry][rx] = 1
            placed += 1

    def count_adj(x, y):
        cnt = 0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and mines[ny][nx]:
                    cnt += 1
        return cnt

    cur = 0
    hold_t = 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            cur = (cur - 1) % (W * H)
            time.sleep_ms(130)
        elif btn_down.value() == 0:
            cur = (cur + 1) % (W * H)
            time.sleep_ms(130)

        if btn_a.value() == 0:
            hold_t += 1
            if hold_t == 12:
                cx, cy = cur % W, cur // W
                if state[cy][cx] == 0:
                    state[cy][cx] = 2
                elif state[cy][cx] == 2:
                    state[cy][cx] = 0
        else:
            if 0 < hold_t < 12:
                cx, cy = cur % W, cur // W
                if state[cy][cx] == 0:
                    if mines[cy][cx] == 1:
                        game_over_screen("МИНА!", "BOOM!", 0)
                        return
                    state[cy][cx] = 1
            hold_t = 0

        fb.fill(BLACK)
        draw_txt(tr("САПЕР (A:ОТКР УДЕРЖ:ФЛАГ)", "MINES (A:OPEN HOLD:FLAG)"), 4, 3, YELLOW)

        safe_left = 0
        for y in range(H):
            for x in range(W):
                px, py = 8 + x * 18, 18 + y * 20
                st = state[y][x]
                if mines[y][x] == 0 and st != 1:
                    safe_left += 1
                if st == 0:
                    fb.fill_rect(px, py, 16, 18, get_bg_box())
                    fb.rect(px, py, 16, 18, get_accent())
                elif st == 2:
                    fb.fill_rect(px, py, 16, 18, ORANGE)
                    fb.text("F", px + 4, py + 5, BLACK)
                else:
                    fb.rect(px, py, 16, 18, GREY)
                    n = count_adj(x, y)
                    if n > 0:
                        cols = [WHITE, CYAN, GREEN, RED, YELLOW, ORANGE, PURPLE, WHITE]
                        fb.text(str(n), px + 4, py + 5, cols[n])

                if y * W + x == cur:
                    fb.rect(px - 1, py - 1, 18, 20, YELLOW)

        show()
        if safe_left == 0:
            time.sleep_ms(300)
            game_over_screen("ПОБЕДА!", "CLEARED!", 100, 11)
            return
        time.sleep_ms(25)

# 13. ТЕТРИС
def play_tetris():
    TW, TH = 10, 16
    board = [[0] * TW for _ in range(TH)]
    shapes = [
        [[1, 1, 1, 1]],
        [[1, 1], [1, 1]],
        [[0, 1, 0], [1, 1, 1]],
        [[1, 0, 0], [1, 1, 1]],
        [[0, 0, 1], [1, 1, 1]],
        [[0, 1, 1], [1, 1, 0]],
        [[1, 1, 0], [0, 1, 1]]
    ]
    s_cols = [CYAN, YELLOW, PURPLE, BLUE, ORANGE, GREEN, RED]

    def new_piece():
        idx_s = random.randint(0, len(shapes) - 1)
        return [row[:] for row in shapes[idx_s]], idx_s + 1, 3, 0

    piece, p_col, px, py = new_piece()
    score, tick = 0, 0
    drop_spd = [18, 12, 7][cfg["diff"]]

    def valid(sh, nx, ny):
        for r, row in enumerate(sh):
            for c, val in enumerate(row):
                if val:
                    bx, by = nx + c, ny + r
                    if bx < 0 or bx >= TW or by >= TH:
                        return False
                    if by >= 0 and board[by][bx]:
                        return False
        return True

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_up.value() == 0 and valid(piece, px - 1, py):
            px -= 1
            time.sleep_ms(100)
        elif btn_down.value() == 0 and valid(piece, px + 1, py):
            px += 1
            time.sleep_ms(100)

        if btn_a.value() == 0:
            rot = [list(row) for row in zip(*piece[::-1])]
            if valid(rot, px, py):
                piece = rot
            time.sleep_ms(150)

        tick += 1
        if tick >= drop_spd:
            tick = 0
            if valid(piece, px, py + 1):
                py += 1
            else:
                for r, row in enumerate(piece):
                    for c, val in enumerate(row):
                        if val and py + r >= 0:
                            board[py + r][px + c] = p_col
                new_b = [row for row in board if any(v == 0 for v in row)]
                cleared = TH - len(new_b)
                if cleared > 0:
                    score += cleared * 100
                    board = [[0] * TW for _ in range(cleared)] + new_b
                piece, p_col, px, py = new_piece()
                if not valid(piece, px, py):
                    game_over_screen("ТЕТРИС!", "GAME OVER", score, 12)
                    return

        fb.fill(BLACK)
        ox = 45
        fb.rect(ox - 2, 12, TW * 7 + 4, TH * 7 + 4, get_accent())
        draw_txt(f"{tr('СЧЕТ', 'SC')}:{score}", 4, 2, YELLOW)
        draw_txt("UP/DN:<>", 2, 40, GREY)
        draw_txt("A:ROT", 2, 55, GREY)

        for r in range(TH):
            for c in range(TW):
                if board[r][c]:
                    fb.fill_rect(ox + c * 7, 14 + r * 7, 6, 6, s_cols[board[r][c] - 1])

        for r, row in enumerate(piece):
            for c, val in enumerate(row):
                if val and py + r >= 0:
                    fb.fill_rect(ox + (px + c) * 7, 14 + (py + r) * 7, 6, 6, s_cols[p_col - 1])

        show()
        time.sleep_ms(20)
# 14. МОРСКОЙ БОЙ (6x6 ПРОТИВ БОТА)
def play_battleship():
    N = 6
    def gen_board():
        b = [[0] * N for _ in range(N)]
        for length in (2, 2, 1, 1, 1, 1):
            placed = False
            while not placed:
                horiz = random.randint(0, 1)
                rx = random.randint(0, N - (length if horiz else 1))
                ry = random.randint(0, N - (1 if horiz else length))
                ok = True
                for k in range(length):
                    nx, ny = rx + (k if horiz else 0), ry + (0 if horiz else k)
                    if b[ny][nx] != 0:
                        ok = False
                if ok:
                    for k in range(length):
                        nx, ny = rx + (k if horiz else 0), ry + (0 if horiz else k)
                        b[ny][nx] = 1
                    placed = True
        return b

    my_b = gen_board()
    en_b = gen_board()
    cur, moves, my_hits, en_hits = 0, 0, 0, 0

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_up.value() == 0:
            cur = (cur - 1) % (N * N)
            time.sleep_ms(120)
        elif btn_down.value() == 0:
            cur = (cur + 1) % (N * N)
            time.sleep_ms(120)

        if btn_a.value() == 0:
            cx, cy = cur % N, cur // N
            if en_b[cy][cx] in (0, 1):
                moves += 1
                if en_b[cy][cx] == 1:
                    en_b[cy][cx] = 3
                    en_hits += 1
                else:
                    en_b[cy][cx] = 2
                    while True:
                        bx, by = random.randint(0, N - 1), random.randint(0, N - 1)
                        if my_b[by][bx] in (0, 1):
                            if my_b[by][bx] == 1:
                                my_b[by][bx] = 3
                                my_hits += 1
                            else:
                                my_b[by][bx] = 2
                            break
            time.sleep_ms(180)

        fb.fill(BLACK)
        draw_txt(f"{tr('ВЫ', 'YOU')}:{en_hits}/8  {tr('БОТ', 'CPU')}:{my_hits}/8", 12, 3, YELLOW)

        for y in range(N):
            for x in range(N):
                px1, py1 = 6 + x * 11, 22 + y * 13
                v1 = my_b[y][x]
                fb.rect(px1, py1, 10, 12, GREY)
                if v1 == 1:
                    fb.fill_rect(px1 + 2, py1 + 2, 6, 8, GREEN)
                elif v1 == 2:
                    fb.fill_rect(px1 + 4, py1 + 5, 2, 2, CYAN)
                elif v1 == 3:
                    fb.fill_rect(px1 + 1, py1 + 1, 8, 10, RED)

                px2, py2 = 88 + x * 11, 22 + y * 13
                v2 = en_b[y][x]
                fb.rect(px2, py2, 10, 12, get_accent())
                if v2 == 2:
                    fb.fill_rect(px2 + 4, py2 + 5, 2, 2, WHITE)
                elif v2 == 3:
                    fb.fill_rect(px2 + 1, py2 + 1, 8, 10, RED)

                if y * N + x == cur:
                    fb.rect(px2 - 1, py2 - 1, 12, 14, YELLOW)

        draw_txt(f"{tr('ВЫСТРЕЛОВ', 'SHOTS')}: {moves}", 28, 110, CYAN)
        show()

        if en_hits >= 8:
            time.sleep_ms(400)
            game_over_screen("ПОБЕДА!", "VICTORY!", moves, 13, True)
            return
        if my_hits >= 8:
            time.sleep_ms(400)
            game_over_screen("ПОТОПЛЕН!", "DEFEATED!", moves)
            return

        time.sleep_ms(20)

# 15. 2048
def play_2048():
    grid = [[0] * 4 for _ in range(4)]
    score = 0
    axis = 0

    def add_tile():
        empty = [(r, c) for r in range(4) for c in range(4) if grid[r][c] == 0]
        if empty:
            r, c = random.choice(empty)
            grid[r][c] = 4 if random.randint(1, 10) == 1 else 2

    def slide_line(line):
        nonlocal score
        nums = [x for x in line if x != 0]
        res = []
        skip = False
        for i in range(len(nums)):
            if skip:
                skip = False
                continue
            if i + 1 < len(nums) and nums[i] == nums[i + 1]:
                val = nums[i] * 2
                res.append(val)
                score += val
                skip = True
            else:
                res.append(nums[i])
        return res + [0] * (4 - len(res))

    add_tile()
    add_tile()

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_a.value() == 0:
            axis = 1 - axis
            time.sleep_ms(180)

        moved = False
        if btn_up.value() == 0:
            old = [row[:] for row in grid]
            if axis == 0:
                for c in range(4):
                    col = slide_line([grid[r][c] for r in range(4)])
                    for r in range(4):
                        grid[r][c] = col[r]
            else:
                for r in range(4):
                    grid[r] = slide_line(grid[r])
            moved = (grid != old)
            time.sleep_ms(160)
        elif btn_down.value() == 0:
            old = [row[:] for row in grid]
            if axis == 0:
                for c in range(4):
                    col = slide_line([grid[r][c] for r in range(3, -1, -1)])[::-1]
                    for r in range(4):
                        grid[r][c] = col[r]
            else:
                for r in range(4):
                    grid[r] = slide_line(grid[r][::-1])[::-1]
            moved = (grid != old)
            time.sleep_ms(160)

        if moved:
            add_tile()
            has_moves = any(0 in row for row in grid)
            if not has_moves:
                for r in range(4):
                    for c in range(4):
                        if (r < 3 and grid[r][c] == grid[r+1][c]) or (c < 3 and grid[r][c] == grid[r][c+1]):
                            has_moves = True
            if not has_moves:
                game_over_screen("НЕТ ХОДОВ", "GAME OVER", score, 14)
                return

        fb.fill(BLACK)
        draw_txt(f"2048 {tr('СЧ', 'SC')}:{score}", 4, 3, YELLOW)
        mode_s = tr("ОСЬ:ВЕРТ", "AXIS:V") if axis == 0 else tr("ОСЬ:ГОР", "AXIS:H")
        draw_txt(mode_s, 102, 3, CYAN)

        t_cols = {0: get_bg_box(), 2: GREY, 4: BLUE, 8: CYAN, 16: GREEN, 32: ORANGE, 64: RED, 128: PURPLE}
        for r in range(4):
            for c in range(4):
                v = grid[r][c]
                px, py = 12 + c * 35, 18 + r * 26
                col = t_cols.get(v, YELLOW)
                fb.fill_rect(px, py, 32, 23, col)
                fb.rect(px, py, 32, 23, WHITE)
                if v > 0:
                    s = str(v)
                    fb.text(s, px + 16 - len(s) * 4, py + 8, BLACK if v in (2, 8, 16, 256, 512, 1024, 2048) else WHITE)

        show()
        time.sleep_ms(20)

# 16. ПРЫГУН / DOODLE JUMP
def play_jumper():
    px, py, vy = 76.0, 90.0, -5.5
    plats = [[random.randint(10, 125), 115 - i * 18] for i in range(7)]
    plats[0] = [66, 115]
    score = 0

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_up.value() == 0:
            px -= 3.5
        if btn_down.value() == 0:
            px += 3.5
        if px < -6:
            px = 158.0
        elif px > 158:
            px = -6.0

        vy += 0.25
        py += vy

        if vy > 0:
            for p in plats:
                if p[0] - 8 <= px <= p[0] + 24 and p[1] - 6 <= py + 10 <= p[1] + 4:
                    vy = -5.6

        if py < 50:
            diff_y = 50 - py
            py = 50
            score += int(diff_y)
            for p in plats:
                p[1] += diff_y
                if p[1] > 126:
                    p[1] = random.randint(-5, 5)
                    p[0] = random.randint(8, 126)

        if py > 128:
            game_over_screen("УПАЛ!", "FELL!", score, 15)
            return

        fb.fill(BLACK)
        draw_txt(f"{tr('ВЫСОТА', 'ALT')}: {score}", 4, 3, YELLOW)
        for p in plats:
            fb.fill_rect(int(p[0]), int(p[1]), 24, 4, GREEN)
        fb.fill_rect(int(px), int(py), 8, 10, CYAN)
        fb.fill_rect(int(px) + 2, int(py) + 2, 4, 3, WHITE)
        show()
        time.sleep_ms(diff_delay())

# 17. ТАМАГОЧИ 90-Х (С АВТОСОХРАНЕНИЕМ)
def play_tamagotchi():
    pet = cfg["pet"]
    act_idx = 0
    tick = 0
    acts = [
        tr("ЕДА", "FEED"),
        tr("ИГРА", "PLAY"),
        tr("СОН", "SLEEP"),
        tr("УБОРКА", "CLEAN"),
        tr("СБРОС", "RESET")
    ]
    while True:
        if btn_b.value() == 0:
            save_data()
            time.sleep_ms(200)
            return

        if btn_up.value() == 0:
            act_idx = (act_idx - 1) % 5
            time.sleep_ms(140)
        elif btn_down.value() == 0:
            act_idx = (act_idx + 1) % 5
            time.sleep_ms(140)

        tick += 1
        if tick % 180 == 0 and pet["stg"] > 0:
            if pet["slp"] == 0:
                pet["hun"] = max(0, pet["hun"] - 1)
                pet["hap"] = max(0, pet["hap"] - 1)
                if random.randint(1, 3) == 1:
                    pet["poo"] = 1
            else:
                pet["hap"] = min(4, pet["hap"] + 1)

        if btn_a.value() == 0:
            if act_idx == 0 and pet["slp"] == 0:
                pet["hun"] = min(4, pet["hun"] + 1)
                pet["xp"] += 2
            elif act_idx == 1 and pet["slp"] == 0:
                pet["hap"] = min(4, pet["hap"] + 1)
                pet["xp"] += 3
            elif act_idx == 2:
                pet["slp"] = 1 - pet["slp"]
            elif act_idx == 3:
                pet["poo"] = 0
                pet["xp"] += 1
            elif act_idx == 4:
                pet.update({"stg": 0, "xp": 0, "hun": 4, "hap": 4, "slp": 0, "poo": 0})

            if pet["stg"] == 0 and pet["xp"] >= 5:
                pet["stg"] = 1
            elif pet["stg"] == 1 and pet["xp"] >= 20:
                pet["stg"] = 2
            save_data()
            time.sleep_ms(180)

        if pet["xp"] > cfg["rec"][16]:
            cfg["rec"][16] = pet["xp"]

        fb.fill(BLACK)
        fb.rect(4, 4, 152, 120, get_accent())
        draw_txt(f"{tr('СЫТ', 'HUN')}:{pet['hun']}/4 {tr('СЧАСТ', 'HAP')}:{pet['hap']}/4", 10, 10, YELLOW)
        draw_txt(f"XP:{pet['xp']}", 108, 24, CYAN)

        # Отрисовка питомца по центру
        cx, cy = 72, 48 + ((tick // 12) % 2) * 2
        if pet["stg"] == 0:
            fb.fill_rect(cx + 2, cy, 12, 18, WHITE)
            fb.rect(cx, cy + 3, 16, 12, CYAN)
        elif pet["stg"] == 1:
            fb.fill_rect(cx, cy + 2, 16, 14, GREEN)
            fb.pixel(cx + 4, cy + 6, BLACK)
            fb.pixel(cx + 11, cy + 6, BLACK)
        else:
            fb.fill_rect(cx - 2, cy - 2, 20, 18, CYAN)
            fb.fill_rect(cx + 2, cy - 6, 4, 4, YELLOW)
            fb.fill_rect(cx + 10, cy - 6, 4, 4, YELLOW)
            fb.pixel(cx + 4, cy + 4, BLACK)
            fb.pixel(cx + 11, cy + 4, BLACK)

        if pet["slp"] == 1:
            fb.text("Zzz", cx + 18, cy - 4, WHITE)
        if pet["poo"] == 1:
            fb.fill_rect(cx + 26, cy + 10, 7, 7, ORANGE)

        # Меню действий снизу
        fb.fill_rect(10, 96, 140, 20, get_bg_box())
        fb.rect(10, 96, 140, 20, YELLOW)
        draw_txt(f"< {acts[act_idx]} >  [A]", 28, 102, YELLOW)
        show()
        time.sleep_ms(30)

# 18. ЖИЗНЬ КОНВЕЯ (КЛЕТОЧНЫЙ АВТОМАТ B3/S23)
def play_life():
    CW, CH = 32, 22
    alive = set()
    preset = 0
    gen = 0

    def load_p(p):
        nonlocal alive, gen
        alive = set()
        gen = 0
        if p == 0:
            # R-пентамино
            for dx, dy in ((1,0),(2,0),(0,1),(1,1),(1,2)):
                alive.add((15 + dx, 10 + dy))
        elif p == 1:
            # Планер + Мигалка
            for dx, dy in ((1,0),(2,1),(0,2),(1,2),(2,2)):
                alive.add((4 + dx, 4 + dy))
            for dx in range(3):
                alive.add((20 + dx, 12))
        else:
            for y in range(CH):
                for x in range(CW):
                    if random.randint(1, 4) == 1:
                        alive.add((x, y))

    load_p(0)
    paused = False

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0:
            paused = not paused
            time.sleep_ms(180)
        if btn_up.value() == 0:
            preset = (preset + 1) % 3
            load_p(preset)
            time.sleep_ms(180)
        elif btn_down.value() == 0:
            load_p(2)
            time.sleep_ms(180)

        if not paused:
            counts = {}
            for x, y in alive:
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        pos = ((x + dx) % CW, (y + dy) % CH)
                        counts[pos] = counts.get(pos, 0) + 1
            new_a = set()
            for pos, c in counts.items():
                if c == 3 or (c == 2 and pos in alive):
                    new_a.add(pos)
            alive = new_a
            gen += 1
            if gen > cfg["rec"][17]:
                cfg["rec"][17] = gen

        fb.fill(BLACK)
        draw_txt(f"LIFE {tr('ПОК', 'GEN')}:{gen} {tr('ЖИВ', 'N')}:{len(alive)}", 4, 2, GREEN)
        fb.rect(0, 14, 160, 112, get_accent())
        for x, y in alive:
            fb.fill_rect(x * 5 + 1, 15 + y * 5, 4, 4, CYAN)
        show()
        time.sleep_ms(70)
# 19. УБЕЖИЩЕ-11 (ВЫЖИВАНИЕ БУНКЕРА 10 ДНЕЙ)
def play_vault():
    day, ppl, food, scrap, rad, hp = 1, 6, 25, 10, 0, 100
    act = 0
    log = tr("ВЫЖИВИТЕ 10 ДНЕЙ!", "SURVIVE 10 DAYS!")
    opts = [
        tr("1. ВЫЛАЗКА ЗА ЕДОЙ", "1. SCAVENGE FOOD"),
        tr("2. СБОР МЕТАЛЛОЛОМА", "2. GATHER SCRAP"),
        tr("3. РЕМОНТ ФИЛЬТРОВ", "3. FIX FILTERS"),
        tr("4. ЗАВЕРШИТЬ ДЕНЬ", "4. NEXT DAY")
    ]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            act = (act - 1) % 4
            time.sleep_ms(140)
        elif btn_down.value() == 0:
            act = (act + 1) % 4
            time.sleep_ms(140)

        if btn_a.value() == 0:
            if act == 0:
                if ppl > 1:
                    f = random.randint(6, 12)
                    food += f
                    rad = min(100, rad + 15)
                    log = f"+{f} {tr('ЕДЫ', 'FOOD')}, +15 RAD"
                else:
                    log = tr("МАЛО ЛЮДЕЙ!", "NEED PEOPLE!")
            elif act == 1:
                s = random.randint(5, 11)
                scrap += s
                rad = min(100, rad + 10)
                log = f"+{s} {tr('ЛОМА', 'SCRAP')}, +10 RAD"
            elif act == 2:
                if scrap >= 8:
                    scrap -= 8
                    rad = max(0, rad - 30)
                    hp = min(100, hp + 15)
                    log = tr("ФИЛЬТРЫ ОЧИЩЕНЫ!", "FILTERS CLEANED!")
                else:
                    log = tr("НУЖНО 8 ЛОМА!", "NEED 8 SCRAP!")
            elif act == 3:
                if food >= ppl:
                    food -= ppl
                else:
                    food = 0
                    hp -= 25
                if rad >= 60:
                    hp -= 20
                if random.randint(1, 3) == 1:
                    if scrap >= 6:
                        scrap -= 6
                        log = tr("РЕЙД ОТБИТ (-6 ЛОМА)", "RAID STOPPED!")
                    else:
                        ppl -= 1
                        log = tr("РЕЙД! -1 ЧЕЛОВЕК", "RAID! -1 PERSON")
                else:
                    log = tr("НОЧЬ ПРОШЛА ТИХО", "QUIET NIGHT")
                day += 1

            if ppl <= 0 or hp <= 0:
                game_over_screen("БУНКЕР ПАЛ", "VAULT LOST", day - 1, 18)
                return
            if day > 10:
                game_over_screen("СПАСЕНЫ!", "SURVIVED!", ppl * 100 + food, 18)
                return
            time.sleep_ms(200)

        fb.fill(BLACK)
        fb.fill_rect(0, 0, 160, 14, get_bg_box())
        draw_txt(f"{tr('ДЕНЬ', 'DAY')}:{day}/10 {tr('ЛЮДИ', 'PPL')}:{ppl} HP:{hp}", 4, 3, YELLOW)
        draw_txt(f"{tr('ЕДА', 'FD')}:{food} {tr('ЛОМ', 'SC')}:{scrap} RAD:{rad}%", 4, 18, CYAN)
        fb.hline(0, 29, 160, get_accent())

        for i, op in enumerate(opts):
            yp = 34 + i * 17
            if i == act:
                fb.fill_rect(4, yp - 2, 152, 14, get_bg_box())
                draw_txt("> " + op, 8, yp, YELLOW)
            else:
                draw_txt("  " + op, 8, yp, WHITE)

        fb.hline(0, 106, 160, GREY)
        draw_txt(log, 6, 112, GREEN)
        show()
        time.sleep_ms(25)

# 20. СМОТРИТЕЛЬ / BEHOLDER (7 ДНЕЙ НАДЗОРА)
def play_beholder():
    day, money, rep, d_hp = 1, 350, 80, 100
    clues = 0
    act = 0
    msg = tr("СЛЕДИТЕ ЗА ЖИЛЬЦАМИ", "WATCH TENANTS")
    opts = [
        tr("1. ТАЙНЫЙ ОБЫСК", "1. SEARCH ROOM"),
        tr("2. ШАНТАЖ (+250Р)", "2. BLACKMAIL (+250)"),
        tr("3. ДОНОС (+150Р +REP)", "3. REPORT (+REP)"),
        tr("4. ЛЕКАРСТВА (-200Р)", "4. BUY MEDS (-200)"),
        tr("5. СЛЕДУЮЩИЙ ДЕНЬ", "5. END DAY")
    ]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            act = (act - 1) % 5
            time.sleep_ms(140)
        elif btn_down.value() == 0:
            act = (act + 1) % 5
            time.sleep_ms(140)

        if btn_a.value() == 0:
            if act == 0:
                if random.randint(1, 4) == 1:
                    rep -= 25
                    msg = tr("ПОЙМАЛИ! -25 REP", "CAUGHT! -25 REP")
                else:
                    clues += 1
                    msg = tr("УЛИКА НАЙДЕНА!", "CLUE FOUND!")
            elif act == 1:
                if clues > 0:
                    clues -= 1
                    money += 250
                    msg = tr("ШАНТАЖ УДАЛСЯ +250Р", "EXTORTED +250!")
                else:
                    msg = tr("НЕТ УЛИК!", "NO CLUES!")
            elif act == 2:
                if clues > 0:
                    clues -= 1
                    money += 150
                    rep = min(100, rep + 20)
                    msg = tr("ЖИЛЕЦ АРЕСТОВАН!", "TENANT ARRESTED!")
                else:
                    msg = tr("НЕТ УЛИК!", "NO CLUES!")
            elif act == 3:
                if money >= 200:
                    money -= 200
                    d_hp = min(100, d_hp + 45)
                    msg = tr("ДОЧЬ ВЫЛЕЧЕНА!", "DAUGHTER HEALED!")
                else:
                    msg = tr("МАЛО ДЕНЕГ!", "NO MONEY!")
            elif act == 4:
                tax = 120 + day * 15
                money -= tax
                d_hp -= 22
                day += 1
                msg = f"{tr('НАЛОГ', 'TAX')}: -{tax}Р"

            if money < 0 or rep <= 0 or d_hp <= 0:
                game_over_screen("УВОЛЕН!", "GAME OVER", day - 1, 19)
                return
            if day > 7:
                game_over_screen("ВЫЖИЛИ!", "VICTORY!", money + rep * 5, 19)
                return
            time.sleep_ms(200)

        fb.fill(BLACK)
        fb.fill_rect(0, 0, 160, 14, get_bg_box())
        draw_txt(f"{tr('ДН', 'D')}:{day}/7 {money}Р REP:{rep}", 4, 3, YELLOW)
        draw_txt(f"{tr('ДОЧЬ', 'HP')}:{d_hp}% {tr('УЛИК', 'CLUE')}:{clues}", 4, 17, CYAN)

        for i, op in enumerate(opts):
            yp = 30 + i * 15
            if i == act:
                fb.fill_rect(4, yp - 1, 152, 13, get_bg_box())
                draw_txt("> " + op, 8, yp, YELLOW)
            else:
                draw_txt("  " + op, 8, yp, WHITE)

        fb.hline(0, 108, 160, GREY)
        draw_txt(msg, 6, 113, GREEN)
        show()
        time.sleep_ms(25)

# 21. КИБЕР-ПОДЗЕМЕЛЬЕ (РОГАЛИК 10x7)
def play_dungeon():
    W, H = 10, 7
    floor, hp, max_hp, atk, gold = 1, 100, 100, 15, 10

    def gen_floor():
        g = [[0] * W for _ in range(H)]
        for _ in range(10):
            g[random.randint(0, H - 1)][random.randint(0, W - 1)] = 1 # стена
        for _ in range(3):
            g[random.randint(0, H - 1)][random.randint(0, W - 1)] = 2 # золото
        for _ in range(3):
            g[random.randint(0, H - 1)][random.randint(0, W - 1)] = 3 # монстр
        g[0][0] = 0
        g[H - 1][W - 1] = 4 # выход
        return g

    grid = gen_floor()
    px, py = 0, 0
    axis = 0 # 0 = ГОРИЗОНТАЛЬ, 1 = ВЕРТИКАЛЬ

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_a.value() == 0:
            axis = 1 - axis
            time.sleep_ms(160)

        nx, ny = px, py
        if btn_up.value() == 0:
            if axis == 0:
                nx = max(0, px - 1)
            else:
                ny = max(0, py - 1)
            time.sleep_ms(130)
        elif btn_down.value() == 0:
            if axis == 0:
                nx = min(W - 1, px + 1)
            else:
                ny = min(H - 1, py + 1)
            time.sleep_ms(130)

        if (nx, ny) != (px, py):
            cell = grid[ny][nx]
            if cell != 1:
                px, py = nx, ny
                if cell == 2:
                    gold += random.randint(10, 20)
                    grid[py][px] = 0
                elif cell == 3:
                    m_hp = 20 + floor * 8
                    m_atk = 5 + floor * 2
                    while m_hp > 0 and hp > 0:
                        m_hp -= atk
                        if m_hp > 0:
                            hp -= m_atk
                    if hp <= 0:
                        game_over_screen("ПОГИБ!", "SLAIN!", floor, 20)
                        return
                    gold += 15
                    grid[py][px] = 0
                elif cell == 4:
                    floor += 1
                    if gold >= 20:
                        gold -= 20
                        hp = min(max_hp, hp + 40)
                        atk += 3
                    grid = gen_floor()
                    px, py = 0, 0

        fb.fill(BLACK)
        draw_txt(f"{tr('ЭТ', 'FL')}:{floor} HP:{hp} {gold}$", 4, 2, YELLOW)
        draw_txt("V" if axis == 1 else "H", 146, 2, CYAN)

        for y in range(H):
            for x in range(W):
                bx, by = 10 + x * 14, 16 + y * 15
                v = grid[y][x]
                fb.rect(bx, by, 13, 14, GREY)
                if v == 1:
                    fb.fill_rect(bx + 1, by + 1, 11, 12, GREY)
                elif v == 2:
                    fb.fill_rect(bx + 4, by + 4, 5, 6, YELLOW)
                elif v == 3:
                    fb.fill_rect(bx + 2, by + 2, 9, 10, RED)
                elif v == 4:
                    fb.fill_rect(bx + 2, by + 2, 9, 10, GREEN)

        fb.fill_rect(12 + px * 14, 18 + py * 15, 9, 10, CYAN)
        show()
        time.sleep_ms(25)
# ==================== ПРОГРАММЫ (15 ШТУК) ====================

# 1. СЧЕТЧИК
def app_clicker():
    cnt = 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0:
            cnt += 1
            time.sleep_ms(150)
        if btn_down.value() == 0 and cnt > 0:
            cnt -= 1
            time.sleep_ms(150)
        if btn_up.value() == 0:
            cnt = 0
            time.sleep_ms(150)
        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("СЧЕТЧИК", "COUNTER"), 45, 16, YELLOW)
        fb.text(str(cnt), 72 - len(str(cnt)) * 4, 55, WHITE)
        draw_txt(tr("A:+1 ВНИЗ:-1 ВВЕРХ:0", "A:+1 DN:-1 UP:0"), 14, 102, GREEN)
        show()

# 2. КУБИК D6
def app_dice():
    val = 6
    dots = {
        1: [(80, 61)],
        2: [(67, 48), (93, 74)],
        3: [(67, 48), (80, 61), (93, 74)],
        4: [(67, 48), (93, 48), (67, 74), (93, 74)],
        5: [(67, 48), (93, 48), (80, 61), (67, 74), (93, 74)],
        6: [(67, 48), (93, 48), (67, 61), (93, 61), (67, 74), (93, 74)]
    }
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0 or btn_up.value() == 0:
            for _ in range(6):
                val = random.randint(1, 6)
                fb.fill(BLACK)
                fb.rect(55, 38, 50, 50, WHITE)
                fb.text(str(val), 76, 60, YELLOW)
                show()
                time.sleep_ms(50)
        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("КУБИК D6", "DICE D6"), 48, 14, YELLOW)
        fb.fill_rect(55, 36, 50, 50, WHITE)
        fb.rect(55, 36, 50, 50, RED)
        for dx, dy in dots[val]:
            fb.fill_rect(dx - 3, dy - 3, 6, 6, BLACK)
        draw_txt(tr("НАЖМИ [A] БРОСИТЬ", "PRESS [A] TO ROLL"), 22, 102, GREEN)
        show()
        time.sleep_ms(30)

# 3. ФОНАРИК
def app_torch():
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        fb.fill(WHITE)
        fb.text("B: EXIT", 52, 116, GREY)
        show()
        time.sleep_ms(50)

# 4. О СИСТЕМЕ
def app_sysinfo():
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        gc.collect()
        free_kb = gc.mem_free() // 1024
        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("О СИСТЕМЕ", "SYSTEM INFO"), 36, 14, YELLOW)
        draw_txt("CPU: ESP32-S3 240MHZ", 14, 36, WHITE)
        draw_txt(f"RAM {tr('СВОБ', 'FREE')}: {free_kb} KB", 14, 54, GREEN)
        draw_txt("OS: LOPI OS V5.0", 14, 72, CYAN)
        draw_txt(tr("[B] НАЗАД", "[B] BACK"), 45, 102, GREY)
        show()
        time.sleep_ms(100)

# 5. ГЕНЕРАТОР ПАРОЛЕЙ
def app_passgen():
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789!@#$%&*"
    pwd = "".join([chars[random.randint(0, len(chars) - 1)] for _ in range(12)])
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0 or btn_up.value() == 0:
            pwd = "".join([chars[random.randint(0, len(chars) - 1)] for _ in range(12)])
            time.sleep_ms(200)
        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("ГЕН. ПАРОЛЕЙ", "PASS GEN"), 32, 16, YELLOW)
        fb.fill_rect(14, 48, 132, 24, get_bg_box())
        fb.rect(14, 48, 132, 24, WHITE)
        fb.text(pwd, 32, 56, GREEN)
        draw_txt(tr("[A] НОВЫЙ ПАРОЛЬ", "[A] NEW PASSWORD"), 20, 96, CYAN)
        show()
        time.sleep_ms(30)

# 6. СЕКУНДОМЕР
def app_stopwatch():
    running = False
    elapsed = 0
    last_t = time.ticks_ms()
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        now = time.ticks_ms()
        if running:
            elapsed += time.ticks_diff(now, last_t)
        last_t = now

        if btn_a.value() == 0:
            running = not running
            time.sleep_ms(200)
        if btn_up.value() == 0:
            running = False
            elapsed = 0
            time.sleep_ms(200)

        sec = (elapsed // 1000) % 60
        mins = (elapsed // 60000)
        ms = (elapsed % 1000) // 10
        t_str = f"{mins:02d}:{sec:02d}.{ms:02d}"

        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("СЕКУНДОМЕР", "STOPWATCH"), 36, 16, YELLOW)
        fb.text(t_str, 48, 54, GREEN if running else WHITE)
        draw_txt(tr("[A] СТАРТ/СТОП", "[A] START/STOP"), 24, 86, CYAN)
        draw_txt(tr("[ВВЕРХ] СБРОС", "[UP] RESET"), 34, 102, GREY)
        show()
        time.sleep_ms(20)

# 7. МАТРИЦА
def app_matrix():
    cols = 20
    drops = [random.randint(-15, 0) for _ in range(cols)]
    syms = "0123456789ABCDEFXYZ#$%"
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        fb.fill(BLACK)
        for i in range(cols):
            y = drops[i] * 8
            if 0 <= y < 128:
                ch = syms[random.randint(0, len(syms) - 1)]
                fb.text(ch, i * 8, y, WHITE)
            if 0 <= y - 8 < 128:
                ch2 = syms[random.randint(0, len(syms) - 1)]
                fb.text(ch2, i * 8, y - 8, GREEN)
            if 0 <= y - 16 < 128:
                ch3 = syms[random.randint(0, len(syms) - 1)]
                fb.text(ch3, i * 8, y - 16, DGREEN)
            drops[i] += 1
            if drops[i] * 8 > 140:
                drops[i] = random.randint(-8, 0)
        show()
        time.sleep_ms(45)

# 8. ТАБЛИЦА РЕКОРДОВ (21 ИГРА)
def app_records():
    names = [
        tr("ПОНГ", "PONG"), tr("ДИНОЗАВР", "DINO"), tr("ЗМЕЙКА", "SNAKE"),
        tr("LOPI", "LOPI"), tr("ПТИЧКА", "FLAPPY"), tr("АРКАНОИД", "BREAK"),
        tr("ГОНКИ", "RACING"), tr("МЕТЕОРЫ", "METEORS"), tr("ЛОВЕЦ", "CATCH"),
        tr("ХАКЕР", "HACKER"), tr("ХОЛОДИЛ.", "FRIDGE"), tr("САПЕР", "MINES"),
        tr("ТЕТРИС", "TETRIS"), tr("МОР. БОЙ", "BATTLESHIP"),
        tr("2048", "2048"), tr("ПРЫГУН", "JUMPER"), tr("ТАМАГОЧИ", "PET XP"),
        tr("ЖИЗНЬ", "LIFE"), tr("УБЕЖИЩЕ", "VAULT"), tr("СМОТРИТ.", "WATCH"),
        tr("ПОДЗЕМ.", "DUNGEON")
    ]
    offset = 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            offset = (offset - 1) % 18
            time.sleep_ms(140)
        elif btn_down.value() == 0:
            offset = (offset + 1) % 18
            time.sleep_ms(140)
        if btn_a.value() == 0:
            cfg["rec"] = [0] * 21
            save_data()
            time.sleep_ms(200)

        fb.fill(BLACK)
        fb.fill_rect(0, 0, 160, 18, get_bg_box())
        fb.hline(0, 18, 160, get_accent())
        draw_txt(tr("РЕКОРДЫ (21 ИГРА)", "RECORDS (21 GAMES)"), 8, 5, YELLOW)

        for r in range(4):
            gi = offset + r
            yp = 25 + r * 20
            draw_txt(f"{gi + 1}. {names[gi]}", 10, yp, WHITE)
            val_s = str(cfg["rec"][gi])
            fb.text(val_s, 148 - len(val_s) * 8, yp, CYAN)

        fb.hline(0, 111, 160, get_bg_box())
        draw_txt(tr("[A] СБРОС  [B] ВЫХОД", "[A] RESET  [B] BACK"), 10, 115, RED)
        show()
        time.sleep_ms(30)

# 9. КАЛЬКУЛЯТОР
def app_calc():
    a, b, op, stage = 0, 0, 0, 0
    ops = ["+", "-", "*", "/"]
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            if stage == 0:
                a += 1
            elif stage == 1:
                op = (op + 1) % 4
            elif stage == 2:
                b += 1
            time.sleep_ms(130)
        elif btn_down.value() == 0:
            if stage == 0:
                a -= 1
            elif stage == 1:
                op = (op - 1) % 4
            elif stage == 2:
                b -= 1
            time.sleep_ms(130)
        if btn_a.value() == 0:
            stage = (stage + 1) % 4
            if stage == 0:
                a, b, op = 0, 0, 0
            time.sleep_ms(200)

        res = ""
        if stage == 3:
            if op == 0:
                res = str(a + b)
            elif op == 1:
                res = str(a - b)
            elif op == 2:
                res = str(a * b)
            elif op == 3:
                res = str(round(a / b, 2)) if b != 0 else "ERR"

        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("КАЛЬКУЛЯТОР", "CALCULATOR"), 34, 14, YELLOW)
        fb.fill_rect(14, 38, 132, 34, get_bg_box())
        fb.rect(14, 38, 132, 34, WHITE)

        expr = f"{a} {ops[op]} {b}" + (f" = {res}" if stage == 3 else "")
        fb.text(expr, 20, 51, YELLOW if stage == 3 else GREEN)

        hints = [
            tr("ВВОД A (UP/DN) [A]:ДАЛЕЕ", "SET A (UP/DN) [A]:NEXT"),
            tr("ЗНАК (UP/DN) [A]:ДАЛЕЕ", "SIGN (UP/DN) [A]:NEXT"),
            tr("ВВОД B (UP/DN) [A]:РЕШИТЬ", "SET B (UP/DN) [A]:SOLVE"),
            tr("[A] НОВЫЙ ПРИМЕР", "[A] NEW CALCULATION")
        ]
        draw_txt(hints[stage], 12, 92, CYAN)
        show()
        time.sleep_ms(25)

# 10. БЛОКНОТ
def app_notepad():
    abc = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-=!?."
    txt = list((cfg["note"] + " " * 14)[:14])
    pos = 0
    while True:
        if btn_b.value() == 0:
            cfg["note"] = "".join(txt).strip()
            save_data()
            time.sleep_ms(200)
            return

        ch_idx = abc.find(txt[pos])
        if ch_idx < 0:
            ch_idx = 0

        if btn_up.value() == 0:
            txt[pos] = abc[(ch_idx + 1) % len(abc)]
            time.sleep_ms(120)
        elif btn_down.value() == 0:
            txt[pos] = abc[(ch_idx - 1) % len(abc)]
            time.sleep_ms(120)

        if btn_a.value() == 0:
            pos = (pos + 1) % 14
            time.sleep_ms(160)

        fb.fill(BLACK)
        fb.rect(6, 6, 148, 116, get_accent())
        draw_txt(tr("БЛОКНОТ", "NOTEPAD"), 48, 14, YELLOW)
        fb.fill_rect(14, 42, 132, 26, get_bg_box())
        fb.rect(14, 42, 132, 26, WHITE)

        for i, c in enumerate(txt):
            cx = 22 + i * 8
            fb.text(c, cx, 50, YELLOW if i == pos else WHITE)
            if i == pos:
                fb.hline(cx, 60, 7, GREEN)

        draw_txt(tr("UP/DN:БУКВА  [A]:СЛЕД.", "UP/DN:CHAR  [A]:NEXT"), 10, 86, CYAN)
        draw_txt(tr("[B] СОХРАНИТЬ И ВЫЙТИ", "[B] SAVE & EXIT"), 14, 102, GREEN)
        show()
        time.sleep_ms(25)

# 11. РИСОВАЛКА / PAINT
def app_paint():
    canvas = bytearray(40 * 28)
    cx, cy = 20, 14
    axis = 0
    c_idx = 1
    pal = [BLACK, WHITE, RED, GREEN, BLUE, YELLOW, CYAN, ORANGE]
    hold_a = 0

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return

        if btn_up.value() == 0:
            if axis == 0:
                cx = (cx - 1) % 40
            else:
                cy = (cy - 1) % 28
            time.sleep_ms(90)
        elif btn_down.value() == 0:
            if axis == 0:
                cx = (cx + 1) % 40
            else:
                cy = (cy + 1) % 28
            time.sleep_ms(90)

        if btn_a.value() == 0:
            hold_a += 1
            if hold_a == 12:
                c_idx = (c_idx + 1) % len(pal)
        else:
            if 0 < hold_a < 12:
                canvas[cy * 40 + cx] = c_idx
                axis = 1 - axis
            hold_a = 0

        fb.fill(BLACK)
        for y in range(28):
            for x in range(40):
                v = canvas[y * 40 + x]
                if v > 0:
                    fb.fill_rect(x * 4, 16 + y * 4, 4, 4, pal[v])

        fb.hline(0, 14, 160, get_accent())
        draw_txt("PAINT", 4, 3, YELLOW)
        fb.fill_rect(54, 2, 10, 10, pal[c_idx])
        fb.rect(54, 2, 10, 10, WHITE)
        draw_txt("V" if axis == 1 else "H", 72, 3, CYAN)
        draw_txt("A:DRAW/COL", 86, 3, GREEN)

        fb.rect(cx * 4, 16 + cy * 4, 4, 4, WHITE if pal[c_idx] != WHITE else RED)
        show()
        time.sleep_ms(20)

# 12. ИНЖЕНЕРНОЕ МЕНЮ (ТЕСТ КНОПОК И ЭКРАНА)
def app_diag():
    mode = 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0:
            mode = (mode + 1) % 4
            time.sleep_ms(200)

        if mode == 0:
            fb.fill(BLACK)
            fb.rect(6, 6, 148, 116, get_accent())
            draw_txt(tr("ТЕСТ ОБОРУДОВАНИЯ", "HARDWARE TEST"), 18, 14, YELLOW)
            u_s = "ON" if btn_up.value() == 0 else "OFF"
            d_s = "ON" if btn_down.value() == 0 else "OFF"
            a_s = "ON" if btn_a.value() == 0 else "OFF"
            fb.text(f"PIN 4 (UP):   {u_s}", 16, 40, GREEN if u_s == "ON" else WHITE)
            fb.text(f"PIN 5 (DOWN): {d_s}", 16, 56, GREEN if d_s == "ON" else WHITE)
            fb.text(f"PIN 6 (A):    {a_s}", 16, 72, GREEN if a_s == "ON" else WHITE)
            draw_txt(tr("[A] ТЕСТ ЭКРАНА [B] ВЫХ", "[A] LCD TEST [B] EXIT"), 10, 102, CYAN)
        else:
            fb.fill([RED, GREEN, BLUE][mode - 1])
            fb.text("PIXEL TEST [A]", 24, 60, WHITE)
        show()
        time.sleep_ms(30)

# 13. НАСТОЯЩИЙ QR-ГЕНЕРАТОР (КОД РИДА-СОЛОМОНА GF(256), ВЕРСИЯ 2 25x25)
def app_qrgen():
    EXP = [0] * 512
    LOG = [0] * 256
    x = 1
    for i in range(255):
        EXP[i] = x
        LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        EXP[i] = EXP[i - 255]

    def gf_mul(a, b):
        return 0 if (a == 0 or b == 0) else EXP[LOG[a] + LOG[b]]

    def rs_encode(data_bytes, nsym=10):
        gen = [1]
        for i in range(nsym):
            nxt = [0] * (len(gen) + 1)
            for j, g in enumerate(gen):
                nxt[j] ^= g
                nxt[j + 1] ^= gf_mul(g, EXP[i])
            gen = nxt
        res = list(data_bytes) + [0] * nsym
        for i in range(len(data_bytes)):
            coef = res[i]
            if coef != 0:
                for j in range(1, len(gen)):
                    res[i + j] ^= gf_mul(gen[j], coef)
        return res[len(data_bytes):]

    def build_qr(text):
        raw = text.encode("utf-8")[:32]
        bits = [0, 1, 0, 0]
        for b in range(7, -1, -1):
            bits.append((len(raw) >> b) & 1)
        for byte in raw:
            for b in range(7, -1, -1):
                bits.append((byte >> b) & 1)
        for _ in range(min(4, 272 - len(bits))):
            bits.append(0)
        while len(bits) % 8 != 0:
            bits.append(0)
        cw = []
        for i in range(0, len(bits), 8):
            v = 0
            for b in range(8):
                v = (v << 1) | bits[i + b]
            cw.append(v)
        pads = [0xEC, 0x11]
        pi = 0
        while len(cw) < 34:
            cw.append(pads[pi % 2])
            pi += 1
        full_cw = cw + rs_encode(cw, 10)
        stream = []
        for byte in full_cw:
            for b in range(7, -1, -1):
                stream.append((byte >> b) & 1)
        stream += [0] * 7

        SZ = 25
        mat = [[None] * SZ for _ in range(SZ)]
        is_f = [[False] * SZ for _ in range(SZ)]

        def set_f(r, c, v):
            if 0 <= r < SZ and 0 <= c < SZ:
                mat[r][c] = 1 if v else 0
                is_f[r][c] = True

        for fr, fc in ((0, 0), (0, SZ - 7), (SZ - 7, 0)):
            for dr in range(-1, 8):
                for dc in range(-1, 8):
                    if 0 <= dr <= 6 and 0 <= dc <= 6:
                        on = (dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4))
                        set_f(fr + dr, fc + dc, on)
                    else:
                        set_f(fr + dr, fc + dc, False)

        for dr in range(-2, 3):
            for dc in range(-2, 3):
                set_f(18 + dr, 18 + dc, (abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)))

        for i in range(8, SZ - 8):
            set_f(6, i, i % 2 == 0)
            set_f(i, 6, i % 2 == 0)

        set_f(SZ - 8, 8, True)
        f_bits = [1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0]
        c1 = [(8,0),(8,1),(8,2),(8,3),(8,4),(8,5),(8,7),(8,8),(7,8),(5,8),(4,8),(3,8),(2,8),(1,8),(0,8)]
        c2 = [(SZ-1,8),(SZ-2,8),(SZ-3,8),(SZ-4,8),(SZ-5,8),(SZ-6,8),(SZ-7,8),(8,SZ-8),(8,SZ-7),(8,SZ-6),(8,SZ-5),(8,SZ-4),(8,SZ-3),(8,SZ-2),(8,SZ-1)]
        for i in range(15):
            set_f(c1[i][0], c1[i][1], f_bits[i] == 1)
            set_f(c2[i][0], c2[i][1], f_bits[i] == 1)

        bi = 0
        up = True
        col = SZ - 1
        while col > 0:
            if col == 6:
                col -= 1
            rows = range(SZ - 1, -1, -1) if up else range(SZ)
            for r in rows:
                for cc in (col, col - 1):
                    if not is_f[r][cc]:
                        bit = stream[bi] if bi < len(stream) else 0
                        bi += 1
                        if (r + cc) % 2 == 0:
                            bit ^= 1
                        mat[r][cc] = bit
            up = not up
            col -= 2
        return mat

    presets = [
        cfg["note"] if cfg["note"] else "LOPI OS V5.0",
        "https://github.com",
        "ESP32-S3 LOPI CONSOLE",
        "PASS:" + "".join([random.choice("ABCDEFGH23456789") for _ in range(8)])
    ]
    p_idx = 0
    qr_mat = build_qr(presets[p_idx])

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0 or btn_up.value() == 0 or btn_down.value() == 0:
            p_idx = (p_idx + 1) % len(presets)
            if p_idx == 3:
                presets[3] = "PASS:" + "".join([random.choice("ABCDEFGH23456789") for _ in range(8)])
            qr_mat = build_qr(presets[p_idx])
            time.sleep_ms(200)

        fb.fill(BLACK)
        fb.fill_rect(16, 4, 108, 108, WHITE)
        for r in range(25):
            for c in range(25):
                if qr_mat[r][c]:
                    fb.fill_rect(20 + c * 4, 8 + r * 4, 4, 4, BLACK)

        draw_txt("QR", 134, 14, YELLOW)
        draw_txt(f"{p_idx+1}/4", 130, 32, CYAN)
        draw_txt("[A]", 130, 56, GREEN)
        draw_txt(presets[p_idx][:18], 8, 116, WHITE)
        show()
        time.sleep_ms(30)

# 14. СПРАВОЧНИК ЭЛЕКТРОНИКИ
def app_guide():
    pages = [
        ("ESP32-S3 SPI", ["TFT CLK: GPIO 12", "TFT MOSI: GPIO 11", "TFT RST: GPIO 9", "TFT DC: GPIO 8", "TFT CS: GPIO 10"]),
        ("КНОПКИ И ЗВУК", ["UP: GPIO 4 (GND)", "DOWN: GPIO 5 (GND)", "BTN A: GPIO 6", "BTN B: GPIO 7", "I2S: 15, 16, 17"]),
        ("СВЕТОДИОДЫ LED", ["ДЛИН. НОГА: + (АНОД)", "КОРОТКАЯ: - (КАТОД)", "РЕЗИСТОР: 220-330 OM", "R=(3.3V-2V)/0.01A"]),
        ("ШИНЫ ДАННЫХ", ["I2C: SDA + SCL (4.7K)", "SPI: MOSI MISO SCK CS", "UART: TX->RX, RX->TX", "АКБ 18650: 3.0-4.2V"])
    ]
    pg = 0
    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            pg = (pg - 1) % len(pages)
            time.sleep_ms(160)
        elif btn_down.value() == 0 or btn_a.value() == 0:
            pg = (pg + 1) % len(pages)
            time.sleep_ms(160)

        fb.fill(BLACK)
        fb.fill_rect(0, 0, 160, 18, get_bg_box())
        fb.hline(0, 18, 160, get_accent())
        title, lines = pages[pg]
        draw_txt(title, 8, 5, YELLOW)
        draw_txt(f"{pg+1}/{len(pages)}", 134, 5, CYAN)

        for i, ln in enumerate(lines):
            draw_txt(ln, 8, 26 + i * 17, WHITE)

        fb.hline(0, 112, 160, get_bg_box())
        draw_txt(tr("[UP/DN] СТР  [B] ВЫХОД", "[UP/DN] PAGE [B] EXIT"), 8, 116, GREEN)
        show()
        time.sleep_ms(30)

# 15. СИМУЛЯТОР ЭПИДЕМИИ (С КРИВОЙ ЗАБОЛЕВАЕМОСТИ)
def app_epidemic():
    pts = [[random.randint(6, 150), random.randint(24, 90), random.choice((-1, 1)), random.choice((-1, 1)), 0, 0] for _ in range(36)]
    pts[0][4] = 1
    pts[1][4] = 1
    quarantine = False
    hist = []
    tick = 0

    while True:
        if btn_b.value() == 0:
            time.sleep_ms(200)
            return
        if btn_a.value() == 0:
            quarantine = not quarantine
            time.sleep_ms(180)
        if btn_up.value() == 0:
            for p in pts:
                if p[4] == 0:
                    p[4] = 2
                    break
            time.sleep_ms(150)

        tick += 1
        spd = 1 if quarantine else 2
        healthy, sick, imm = 0, 0, 0

        for p in pts:
            p[0] += p[2] * spd
            p[1] += p[3] * spd
            if p[0] <= 4 or p[0] >= 152:
                p[2] = -p[2]
            if p[1] <= 22 or p[1] >= 92:
                p[3] = -p[3]

            if p[4] == 1:
                sick += 1
                p[5] += 1
                if p[5] > 180:
                    p[4] = 2
            elif p[4] == 0:
                healthy += 1
            else:
                imm += 1

        for i in range(len(pts)):
            if pts[i][4] == 1:
                for j in range(len(pts)):
                    if pts[j][4] == 0 and abs(pts[i][0] - pts[j][0]) < 6 and abs(pts[i][1] - pts[j][1]) < 6:
                        if random.randint(1, 3) == 1:
                            pts[j][4] = 1

        if tick % 4 == 0:
            hist.append(sick)
            if len(hist) > 150:
                hist.pop(0)

        fb.fill(BLACK)
        draw_txt(f"{tr('ЗД', 'H')}:{healthy} {tr('БОЛ', 'S')}:{sick} {tr('ИМ', 'I')}:{imm}", 4, 2, YELLOW)
        draw_txt("Q:ON" if quarantine else "Q:OFF", 118, 2, RED if quarantine else GREEN)
        fb.rect(2, 18, 156, 78, get_accent())

        for p in pts:
            col = GREEN if p[4] == 0 else (RED if p[4] == 1 else CYAN)
            fb.fill_rect(p[0], p[1], 3, 3, col)

        fb.rect(2, 98, 156, 28, GREY)
        for hx, val in enumerate(hist):
            bar_h = min(24, int(val * 0.7))
            if bar_h > 0:
                fb.vline(4 + hx, 124 - bar_h, bar_h, RED)

        show()
        time.sleep_ms(30)

# ==================== НАСТРОЙКИ С АВТОСОХРАНЕНИЕМ ====================
def open_settings():
    s_idx = 0
    while True:
        if btn_b.value() == 0:
            save_data()
            time.sleep_ms(200)
            return
        if btn_up.value() == 0:
            s_idx = (s_idx - 1) % 3
            time.sleep_ms(170)
        if btn_down.value() == 0:
            s_idx = (s_idx + 1) % 3
            time.sleep_ms(170)
        if btn_a.value() == 0:
            if s_idx == 0:
                cfg["lang"] = 1 - cfg["lang"]
            elif s_idx == 1:
                cfg["theme"] = (cfg["theme"] + 1) % 4
            elif s_idx == 2:
                cfg["diff"] = (cfg["diff"] + 1) % 3
            save_data()
            time.sleep_ms(200)

        fb.fill(BLACK)
        fb.fill_rect(0, 0, 160, 18, get_bg_box())
        fb.hline(0, 18, 160, get_accent())
        draw_txt(tr("НАСТРОЙКИ", "SETTINGS"), 8, 5, YELLOW)

        t_names = [tr("НЕОН", "NEON"), tr("МАТРИЦА", "MATRIX"), tr("ОГОНЬ", "FIRE"), tr("КИБЕР", "CYBER")]
        d_names = [tr("ЛЕГКО", "EASY"), tr("НОРМА", "NORM"), tr("ХАРД", "HARD")]
        items = [
            f"{tr('ЯЗЫК', 'LANG')}: {tr('РУССКИЙ', 'ENGLISH')}",
            f"{tr('ТЕМА', 'THEME')}: {t_names[cfg['theme']]}",
            f"{tr('СЛОЖН', 'DIFF')}: {d_names[cfg['diff']]}"
        ]
        for i, txt in enumerate(items):
            yp = 30 + i * 24
            if i == s_idx:
                fb.fill_rect(6, yp - 3, 148, 18, get_bg_box())
                fb.rect(6, yp - 3, 148, 18, YELLOW)
                draw_txt("> " + txt, 12, yp + 2, YELLOW)
            else:
                draw_txt("  " + txt, 12, yp + 2, WHITE)

        draw_txt(tr("[A] ИЗМЕНИТЬ [B] СОХРАН.", "[A] CHANGE [B] SAVE"), 10, 114, GREEN)
        show()

# ==================== ЗАСТАВКА И ГЛАВНОЕ МЕНЮ V5.0 ====================
for step_b in range(0, 101, 20):
    fb.fill(BLACK)
    fb.rect(10, 18, 140, 92, DBLUE)
    fb.rect(12, 20, 136, 88, CYAN)
    fb.text("LOPI OS v5.0", 32, 38, YELLOW)
    fb.text("21 GAMES + 15 APPS", 8, 56, GREEN)
    fb.rect(30, 80, 100, 8, WHITE)
    fb.fill_rect(31, 81, int(step_b * 0.98), 6, CYAN)
    show()
    time.sleep_ms(100)

tab = 0
idx = 0

while True:
    acc = get_accent()
    bgb = get_bg_box()
    fb.fill(BLACK)

    tabs = [tr("ИГРЫ", "GAMES"), tr("ПРОГИ", "APPS"), tr("ОПЦИИ", "SETUP")]
    for t_i, t_name in enumerate(tabs):
        tx = t_i * 53
        if t_i == tab:
            fb.fill_rect(tx + 1, 1, 51, 16, bgb)
            fb.rect(tx + 1, 1, 51, 16, acc)
            draw_txt(t_name, tx + 6, 5, YELLOW)
        else:
            draw_txt(t_name, tx + 6, 5, GREY)
    fb.hline(0, 18, 160, acc)

    if tab == 0:
        g_list = [
            tr("1. ПОНГ", "1. PONG"),
            tr("2. ДИНОЗАВР", "2. DINO RUN"),
            tr("3. ЗМЕЙКА", "3. SNAKE"),
            tr("4. КОРАБЛЬ LOPI", "4. SHIP LOPI"),
            tr("5. ПТИЧКА", "5. FLAPPY BIRD"),
            tr("6. АРКАНОИД", "6. BREAKOUT"),
            tr("7. ГОНКИ", "7. CAR RACING"),
            tr("8. МЕТЕОРИТЫ", "8. METEORS"),
            tr("9. ЛОВЕЦ МОНЕТ", "9. COIN CATCH"),
            tr("10. ХАКЕР", "10. HACKER"),
            tr("11. ХОЛОДИЛЬНИК", "11. FRIDGE"),
            tr("12. САПЕР", "12. MINESWEEPER"),
            tr("13. ТЕТРИС", "13. TETRIS"),
            tr("14. МОРСКОЙ БОЙ", "14. BATTLESHIP"),
            tr("15. 2048", "15. 2048"),
            tr("16. ПРЫГУН", "16. DOODLE JUMP"),
            tr("17. ТАМАГОЧИ", "17. TAMAGOTCHI"),
            tr("18. ЖИЗНЬ КОНВЕЯ", "18. CONWAY LIFE"),
            tr("19. УБЕЖИЩЕ-11", "19. VAULT-11"),
            tr("20. СМОТРИТЕЛЬ", "20. BEHOLDER"),
            tr("21. ПОДЗЕМЕЛЬЕ", "21. DUNGEON")
        ]
        p_start = (idx // 4) * 4
        for r in range(4):
            gi = p_start + r
            yp = 24 + r * 21
            if gi < len(g_list):
                if gi == idx:
                    fb.fill_rect(6, yp - 2, 142, 16, bgb)
                    fb.rect(6, yp - 2, 142, 16, YELLOW)
                    draw_txt(g_list[gi], 12, yp + 2, YELLOW)
                else:
                    draw_txt(g_list[gi], 12, yp + 2, WHITE)
        fb.rect(152, 24, 4, 84, bgb)
        fb.fill_rect(152, 24 + (idx // 4) * 14, 4, 14, acc)

    elif tab == 1:
        a_list = [
            tr("1. СЧЕТЧИК", "1. COUNTER"),
            tr("2. КУБИК D6", "2. DICE D6"),
            tr("3. ФОНАРИК", "3. TORCH"),
            tr("4. О СИСТЕМЕ", "4. SYS INFO"),
            tr("5. ПАРОЛИ", "5. PASS GEN"),
            tr("6. СЕКУНДОМЕР", "6. STOPWATCH"),
            tr("7. МАТРИЦА", "7. MATRIX"),
            tr("8. РЕКОРДЫ", "8. RECORDS"),
            tr("9. КАЛЬКУЛЯТОР", "9. CALCULATOR"),
            tr("10. БЛОКНОТ", "10. NOTEPAD"),
            tr("11. РИСОВАЛКА", "11. PAINT"),
            tr("12. ТЕСТ ЖЕЛЕЗА", "12. HW TEST"),
            tr("13. QR-ГЕНЕРАТОР", "13. QR GEN"),
            tr("14. СПРАВОЧНИК", "14. GUIDE"),
            tr("15. ЭПИДЕМИЯ", "15. EPIDEMIC")
        ]
        p_start = (idx // 4) * 4
        for r in range(4):
            ai = p_start + r
            yp = 24 + r * 21
            if ai < len(a_list):
                if ai == idx:
                    fb.fill_rect(6, yp - 2, 142, 16, bgb)
                    fb.rect(6, yp - 2, 142, 16, YELLOW)
                    draw_txt(a_list[ai], 12, yp + 2, YELLOW)
                else:
                    draw_txt(a_list[ai], 12, yp + 2, WHITE)
        fb.rect(152, 24, 4, 84, bgb)
        fb.fill_rect(152, 24 + (idx // 4) * 21, 4, 21, acc)

    else:
        draw_txt(tr("НАЖМИ [A] ДЛЯ ВХОДА", "PRESS [A] TO OPEN"), 14, 56, YELLOW)

    fb.hline(0, 113, 160, bgb)
    draw_txt(tr("[A] ВЫБОР  [B] ВКЛАДКА", "[A] OPEN   [B] TAB"), 8, 117, GREEN)
    show()

    if btn_b.value() == 0:
        tab = (tab + 1) % 3
        idx = 0
        time.sleep_ms(200)

    if btn_up.value() == 0:
        limit = 21 if tab == 0 else (15 if tab == 1 else 1)
        idx = (idx - 1) % limit
        time.sleep_ms(160)
    elif btn_down.value() == 0:
        limit = 21 if tab == 0 else (15 if tab == 1 else 1)
        idx = (idx + 1) % limit
        time.sleep_ms(160)

    if btn_a.value() == 0:
        time.sleep_ms(200)
        if tab == 0:
            [play_pong, play_dino, play_snake, play_lopi, play_flappy,
             play_breakout, play_racing, play_dodge, play_catch, play_hacker,
             play_fridge, play_mines, play_tetris, play_battleship,
             play_2048, play_jumper, play_tamagotchi, play_life,
             play_vault, play_beholder, play_dungeon][idx]()
        elif tab == 1:
            [app_clicker, app_dice, app_torch, app_sysinfo,
             app_passgen, app_stopwatch, app_matrix, app_records, app_calc,
             app_notepad, app_paint, app_diag, app_qrgen,
             app_guide, app_epidemic][idx]()
        else:
            open_settings()
