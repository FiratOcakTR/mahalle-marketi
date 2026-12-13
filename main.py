import json
import math
import os
import random
import struct
import sys
import time
import pygame

pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    AUDIO_OK = True
except Exception:
    AUDIO_OK = False

VW, VH = 480, 760
try:
    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
except Exception:
    screen = pygame.display.set_mode((VW, VH))

SW, SH = screen.get_size()
virtual_surf = pygame.Surface((VW, VH))
pygame.display.set_caption("Mahalle Marketi")
clock = pygame.time.Clock()


def compute_view_transform():
    scale = min(SW / VW, SH / VH)
    ox = (SW - VW * scale) * 0.5
    oy = (SH - VH * scale) * 0.5
    return scale, ox, oy


VIEW_SCALE, VIEW_OX, VIEW_OY = compute_view_transform()


def screen_to_virtual(mx, my):
    if VIEW_SCALE <= 0:
        return mx, my
    return (mx - VIEW_OX) / VIEW_SCALE, (my - VIEW_OY) / VIEW_SCALE


def get_font(size, bold=False):
    for name in ("dejavusans", "notosans", "liberation sans", "freesans", "arial"):
        p = pygame.font.match_font(name, bold=bold)
        if p:
            return pygame.font.Font(p, size)
    return pygame.font.SysFont(None, size, bold=bold)


F_LG = get_font(17, True)
F_MD = get_font(14, True)
F_SM = get_font(12, True)
F_XS = get_font(11, False)

BG = (15, 23, 42)
PANEL = (30, 41, 59)
CARD = (39, 52, 73)
BORDER = (71, 85, 105)
TXT = (248, 250, 252)
MUTED = (148, 163, 184)
GOLD = (250, 204, 21)
AMBER = (245, 158, 11)
GREEN = (34, 197, 94)
BLUE = (56, 189, 248)
RED = (239, 68, 68)
PURPLE = (168, 85, 247)
TEAL = (20, 184, 166)
DIAMOND = (103, 232, 249)

SAVE_PATH = "market_save.json"

BANNED_WORDS = [
    "aptal", "salak", "gerizekali", "gerizekalı", "mal", "odun", "ahmak",
    "sik", "siktir", "amk", "aq", "oç", "oc", "piç", "pic", "ibne", "göt",
    "got", "yarrak", "bok", "kahpe", "şerefsiz", "serefsiz", "haysiyetsiz",
    "orospu", "pezevenk", "dangalak", "kaltak", "it", "köpek", "kopek"
]


def normalize_tr(text):
    mapping = str.maketrans("İIĞÜŞÖÇığüşöç", "iigusoçigusoç")
    return text.lower().translate(mapping)


def validate_shop_name(raw):
    clean_name = " ".join(raw.strip().split())
    if len(clean_name) < 2:
        return False, "İsim en az 2 harf olmalı!"
    if len(clean_name) > 18:
        return False, "İsim en fazla 18 harf olabilir!"
    low = normalize_tr(clean_name)
    for bad in BANNED_WORDS:
        if normalize_tr(bad) in low:
            return False, "Bu isim uygunsuz kelimeler içeriyor!"
    return True, clean_name
def build_melody(note_freqs, beat_dur=0.28, wave_mode=0):
    if not AUDIO_OK:
        return None
    try:
        sr = 22050
        samples_per_beat = int(sr * beat_dur)
        buf = bytearray()
        for freq in note_freqs:
            for i in range(samples_per_beat):
                t = i / sr
                env = min(1.0, i / (sr * 0.02)) * max(0.0, 1.0 - (i / samples_per_beat) * 0.65)
                if wave_mode == 0:
                    w = math.sin(2.0 * math.pi * freq * t) * 0.65 + math.sin(2.0 * math.pi * freq * 0.5 * t) * 0.35
                elif wave_mode == 1:
                    w = math.sin(2.0 * math.pi * freq * t) * 0.8 + math.sin(2.0 * math.pi * freq * 1.5 * t) * 0.2
                elif wave_mode == 2:
                    sq = 1.0 if math.sin(2.0 * math.pi * freq * t) >= 0 else -1.0
                    w = sq * 0.35 + math.sin(2.0 * math.pi * freq * 0.5 * t) * 0.55
                elif wave_mode == 3:
                    w = math.sin(2.0 * math.pi * freq * t) * 0.75 + math.sin(2.0 * math.pi * freq * 2.0 * t) * 0.25
                else:
                    tri = 2.0 * abs(2.0 * ((freq * t) - math.floor(freq * t + 0.5))) - 1.0
                    w = tri * 0.5 + math.sin(2.0 * math.pi * freq * t) * 0.5
                sample = int(max(-32767, min(32767, w * env * 4200)))
                buf.extend(struct.pack("<h", sample))
        return pygame.mixer.Sound(buffer=bytes(buf))
    except Exception:
        return None


def build_chime(freq=784.0, dur=0.09):
    if not AUDIO_OK:
        return None
    try:
        sr = 22050
        n = int(sr * dur)
        buf = bytearray()
        for i in range(n):
            t = i / sr
            env = max(0.0, 1.0 - (i / n))
            w = math.sin(2.0 * math.pi * freq * t) * 0.7 + math.sin(2.0 * math.pi * freq * 1.5 * t) * 0.3
            buf.extend(struct.pack("<h", int(max(-32767, min(32767, w * env * 3200)))))
        return pygame.mixer.Sound(buffer=bytes(buf))
    except Exception:
        return None


chime_snd = build_chime(880.0, 0.08)

TRACKS = [
    ("Neşeli Çarşı", [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23,
                      261.63, 392.00, 329.63, 293.66, 246.94, 293.66, 392.00, 293.66], 0.28, 0),
    ("Sabah Kahvesi", [220.00, 261.63, 329.63, 392.00, 329.63, 261.63, 246.94, 293.66,
                       220.00, 261.63, 329.63, 440.00, 392.00, 329.63, 293.66, 261.63], 0.34, 1),
    ("Mahalle Ritim", [196.00, 261.63, 261.63, 329.63, 392.00, 392.00, 440.00, 392.00,
                       196.00, 246.94, 293.66, 349.23, 392.00, 329.63, 293.66, 261.63], 0.26, 2),
    ("Gün Batımı", [293.66, 369.99, 440.00, 369.99, 329.63, 392.00, 493.88, 392.00,
                    293.66, 329.63, 369.99, 440.00, 392.00, 369.99, 329.63, 293.66], 0.32, 3),
    ("Hızlı Pazar", [329.63, 392.00, 523.25, 392.00, 440.00, 523.25, 587.33, 523.25,
                     329.63, 440.00, 392.00, 349.23, 392.00, 329.63, 293.66, 392.00], 0.24, 4),
]

track_sounds = [build_melody(fr, bd, wm) for _, fr, bd, wm in TRACKS]
selected_track = 0
music_on = True


def apply_music():
    if not AUDIO_OK:
        return
    try:
        for snd in track_sounds:
            if snd:
                snd.stop()
        if music_on and track_sounds[selected_track]:
            track_sounds[selected_track].play(loops=-1)
    except Exception:
        pass
shop_name = "Mahalle Marketi"
name_screen = True
name_draft = ""
name_err = ""

money = 950
gems = 2
day = 1
sales = 0
day_sales = 0
day_earned = 0
day_goal = 18
day_goal_done = False
hot_items = [1, 7]
sold_kinds = set()
light_lvl = 1
depot_lvl = 1
cooler_lvl = 1
light_cost = 420
depot_cost = 480
cooler_cost = 450
offline_pct = 15
offline_upg_tl = 10000
offline_upg_gem = 10
branches = 0
BRANCH_TIERS = [
    ("Merkez Caddesi Bayi", 500000, 50, 450),
    ("Sahil Bulvarı Bayi", 1500000, 120, 1250),
    ("Çarşı Meydanı Bayi", 4000000, 250, 3200),
    ("Vadi Plaza Bayi", 90000000, 500, 8000),
]
rep = 0
clean = 100.0
max_cap = 16
mult = 1.15
cap_cost = 280
price_cost = 340
boost_timer = 0.0
last_seen_ts = time.time()
is_admin = False
kb_upper = True
reset_modal = False
reset_input = ""
reset_err = ""

items = [
    {"name": "Ekmek", "buy": 8, "sell": 18, "stock": 8, "col": (217, 119, 6), "cold": False},
    {"name": "Süt", "buy": 16, "sell": 36, "stock": 6, "col": (56, 189, 248), "cold": True},
    {"name": "Elma", "buy": 12, "sell": 27, "stock": 7, "col": (239, 68, 68), "cold": False},
    {"name": "Yumurta", "buy": 24, "sell": 52, "stock": 5, "col": (250, 204, 21), "cold": True},
    {"name": "Peynir", "buy": 32, "sell": 68, "stock": 4, "col": (234, 179, 8), "cold": True},
    {"name": "Çikolata", "buy": 20, "sell": 44, "stock": 5, "col": (120, 53, 15), "cold": False},
    {"name": "Simit", "buy": 9, "sell": 21, "stock": 6, "col": (180, 83, 9), "cold": False},
    {"name": "Domates", "buy": 11, "sell": 25, "stock": 6, "col": (220, 38, 38), "cold": True},
    {"name": "Su", "buy": 5, "sell": 13, "stock": 9, "col": (14, 165, 233), "cold": True},
    {"name": "Muz", "buy": 15, "sell": 34, "stock": 6, "col": (234, 179, 8), "cold": False},
    {"name": "Portakal", "buy": 14, "sell": 31, "stock": 6, "col": (249, 115, 22), "cold": False},
    {"name": "Karpuz", "buy": 22, "sell": 48, "stock": 4, "col": (22, 163, 74), "cold": True},
]

workers = {
    "cashier": {
        "name": "Kasiyer", "n": 0, "max": 3, "cost": 18500, "lvl": 1, "promo_cost": 14000,
        "energy": 100.0, "on_break": False, "col": (14, 165, 233), "info": "Kasayı hızlandırır."
    },
    "courier": {
        "name": "Kurye", "n": 0, "max": 3, "cost": 22000, "lvl": 1, "promo_cost": 16500,
        "energy": 100.0, "on_break": False, "col": (245, 158, 11), "info": "Azalan stoku doldurur."
    },
    "manager": {
        "name": "Yetkili", "n": 0, "max": 3, "cost": 28500, "lvl": 1, "promo_cost": 21000,
        "energy": 100.0, "on_break": False, "col": (168, 85, 247), "info": "Satış gelirini artırır."
    },
    "cleaner": {
        "name": "Temizlikçi", "n": 0, "max": 3, "cost": 15000, "lvl": 1, "promo_cost": 11500,
        "energy": 100.0, "on_break": False, "col": (16, 185, 129), "info": "Hijyeni korur."
    },
}

BLD_TOP, BLD_BOT = 52, 144
BLD_L, BLD_R = 16, VW - 16
DOOR_X = 96

FRT_TOP, FRT_BOT = 144, 366
FRT_L, FRT_R = 16, VW - 16
KASA_X, KASA_Y = 54, 256

stalls = []
for i in range(12):
    stalls.append({
        "id": i,
        "x": 154 + (i % 4) * 78,
        "y": 172 + (i // 4) * 62,
        "w": 66,
        "h": 36,
    })

truck = {
    "active": False,
    "x": float(VW + 55),
    "y": float(FRT_TOP - 14),
    "target_x": float(VW - 56),
    "phase": "arrive",
    "wait": 0.0,
    "pending": [],
}

people = []
dirts = []
floats = []
t_spawn = 0.0
t_courier = 0.0
t_cleaner = 0.0
t_branch = 0.0
t_autosave = 0.0
msg = "Gün 1: Süt & Domates revaçta! Hedef: 18 satış."
tab = "stock"
shop_page = 0
code_input = ""
code_active = False
redeemed_codes = set()

SKINS = [(252, 213, 206), (241, 194, 125), (224, 172, 105), (186, 122, 62)]
SHIRTS = [(59, 130, 246), (236, 72, 153), (168, 85, 247), (249, 115, 22), (20, 184, 166)]


def variety_pct():
    return min(100, int((len(sold_kinds) / len(items)) * 100))


def calc_popularity():
    base = 12 + int(clean * 0.25) + len(sold_kinds) * 3 + (light_lvl - 1) * 7 + (cooler_lvl - 1) * 5 + branches * 8
    return max(5, min(100, base))


def hourly_base_rate():
    avg_sell = sum(it["sell"] for it in items) / max(1, len(items))
    staff_p = sum(w["n"] * (1.0 + (w["lvl"] - 1) * 0.35) for w in workers.values())
    branch_p = sum(BRANCH_TIERS[i][3] for i in range(min(branches, len(BRANCH_TIERS))))
    return max(40.0, avg_sell * 2.2 * mult + staff_p * 18.0 + branch_p + calc_popularity() * 1.4)


def current_branch_cost():
    if branches >= len(BRANCH_TIERS):
        last_tl, last_gem, last_inc = BRANCH_TIERS[-1][1], BRANCH_TIERS[-1][2], BRANCH_TIERS[-1][3]
        factor = 2.2 ** (branches - len(BRANCH_TIERS) + 1)
        return f"Bayi #{branches + 1}", int(last_tl * factor), int(last_gem * 1.6), int(last_inc * 1.5)
    t_name, t_tl, t_gem, t_inc = BRANCH_TIERS[branches]
    return t_name, t_tl, t_gem, t_inc


def draw_money_icon(cx, cy, s=1.0):
    x, y = int(cx), int(cy)
    w, h = max(10, int(13 * s)), max(7, int(9 * s))
    r = pygame.Rect(x - w // 2, y - h // 2, w, h)
    pygame.draw.rect(virtual_surf, (22, 163, 74), r, border_radius=2)
    pygame.draw.rect(virtual_surf, (187, 247, 208), r, 1, border_radius=2)
    pygame.draw.circle(virtual_surf, (187, 247, 208), (x, y), max(2, int(2.0 * s)))


def draw_diamond(cx, cy, r=6, col=DIAMOND):
    x, y = int(cx), int(cy)
    pts = [(x, y - r), (x + int(r * 0.78), y), (x, y + r), (x - int(r * 0.78), y)]
    pygame.draw.polygon(virtual_surf, col, pts)
    pygame.draw.line(virtual_surf, TXT, (x - int(r * 0.5), y - int(r * 0.2)), (x, y - r + 1), 1)
    pygame.draw.polygon(virtual_surf, TXT, pts, 1)


def draw_calendar_icon(cx, cy, s=1.0):
    x, y = int(cx), int(cy)
    w, h = max(10, int(11 * s)), max(10, int(11 * s))
    r = pygame.Rect(x - w // 2, y - h // 2, w, h)
    pygame.draw.rect(virtual_surf, TXT, r, border_radius=2)
    pygame.draw.rect(virtual_surf, BLUE, (r.x, r.y, r.w, max(3, r.h // 3)), border_radius=2)
    pygame.draw.rect(virtual_surf, PANEL, r, 1, border_radius=2)


def roll_day_events():
    global hot_items, day_goal, day_goal_done, day_sales, day_earned
    hot_items = random.sample(range(len(items)), 2)
    day_goal = 18 + (day - 1) * 4
    day_goal_done = False
    day_sales = 0
    day_earned = 0
def save_game(show_msg=False):
    global msg, last_seen_ts
    last_seen_ts = time.time()
    try:
        data = {
            "shop_name": shop_name,
            "name_screen": name_screen,
            "money": money,
            "gems": gems,
            "day": day,
            "sales": sales,
            "day_sales": day_sales,
            "day_earned": day_earned,
            "day_goal": day_goal,
            "day_goal_done": day_goal_done,
            "hot_items": hot_items,
            "sold_kinds": list(sold_kinds),
            "light_lvl": light_lvl,
            "depot_lvl": depot_lvl,
            "cooler_lvl": cooler_lvl,
            "light_cost": light_cost,
            "depot_cost": depot_cost,
            "cooler_cost": cooler_cost,
            "offline_pct": offline_pct,
            "offline_upg_tl": offline_upg_tl,
            "offline_upg_gem": offline_upg_gem,
            "branches": branches,
            "last_seen_ts": last_seen_ts,
            "rep": rep,
            "clean": clean,
            "max_cap": max_cap,
            "mult": mult,
            "cap_cost": cap_cost,
            "price_cost": price_cost,
            "boost_timer": boost_timer,
            "is_admin": is_admin,
            "stocks": [it["stock"] for it in items],
            "workers": workers,
            "music_on": music_on,
            "selected_track": selected_track,
            "redeemed_codes": list(redeemed_codes),
        }
        with open(SAVE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        if show_msg:
            msg = "Oyun manuel olarak kaydedildi!"
    except Exception:
        if show_msg:
            msg = "Kayıt sırasında hata oluştu."


def load_game():
    global shop_name, name_screen, money, gems, day, sales, day_sales, day_earned
    global day_goal, day_goal_done, hot_items, sold_kinds, light_lvl, depot_lvl, cooler_lvl
    global light_cost, depot_cost, cooler_cost, offline_pct, offline_upg_tl, offline_upg_gem
    global branches, last_seen_ts, rep, clean, max_cap, mult, cap_cost, price_cost
    global boost_timer, is_admin, music_on, selected_track, msg
    if not os.path.exists(SAVE_PATH):
        return
    try:
        with open(SAVE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        shop_name = data.get("shop_name", shop_name)
        name_screen = bool(data.get("name_screen", False))
        money = int(data.get("money", money))
        gems = int(data.get("gems", gems))
        day = int(data.get("day", day))
        sales = int(data.get("sales", sales))
        day_sales = int(data.get("day_sales", day_sales))
        day_earned = int(data.get("day_earned", day_earned))
        day_goal = int(data.get("day_goal", 18 + (day - 1) * 4))
        day_goal_done = bool(data.get("day_goal_done", False))
        saved_hot = data.get("hot_items", hot_items)
        if isinstance(saved_hot, list) and len(saved_hot) == 2 and all(isinstance(x, int) and 0 <= x < len(items) for x in saved_hot):
            hot_items = saved_hot
        sold_kinds = set(x for x in data.get("sold_kinds", []) if isinstance(x, int) and 0 <= x < len(items))
        light_lvl = int(data.get("light_lvl", light_lvl))
        depot_lvl = int(data.get("depot_lvl", depot_lvl))
        cooler_lvl = int(data.get("cooler_lvl", cooler_lvl))
        light_cost = int(data.get("light_cost", light_cost))
        depot_cost = int(data.get("depot_cost", depot_cost))
        cooler_cost = int(data.get("cooler_cost", cooler_cost))
        offline_pct = int(data.get("offline_pct", offline_pct))
        offline_upg_tl = int(data.get("offline_upg_tl", offline_upg_tl))
        offline_upg_gem = int(data.get("offline_upg_gem", offline_upg_gem))
        branches = int(data.get("branches", branches))
        prev_ts = float(data.get("last_seen_ts", time.time()))
        rep = int(data.get("rep", rep))
        clean = float(data.get("clean", clean))
        max_cap = int(data.get("max_cap", max_cap))
        mult = float(data.get("mult", mult))
        cap_cost = int(data.get("cap_cost", cap_cost))
        price_cost = int(data.get("price_cost", price_cost))
        boost_timer = float(data.get("boost_timer", 0.0))
        is_admin = bool(data.get("is_admin", False))
        music_on = bool(data.get("music_on", True))
        selected_track = int(data.get("selected_track", 0)) % len(TRACKS)
        stocks = data.get("stocks", [])
        for idx, st_val in enumerate(stocks[:len(items)]):
            items[idx]["stock"] = max(0, min(max_cap, int(st_val)))
        w_saved = data.get("workers", {})
        for k, w in workers.items():
            if k in w_saved:
                for field in ("n", "cost", "lvl", "promo_cost", "energy", "on_break"):
                    if field in w_saved[k]:
                        w[field] = w_saved[k][field]
        redeemed_codes.update(data.get("redeemed_codes", []))
        elapsed = max(0.0, min(43200.0, time.time() - prev_ts))
        if elapsed >= 10.0 and not name_screen:
            off_gain = int((hourly_base_rate() * (elapsed / 3600.0)) * (offline_pct / 100.0))
            if off_gain > 0:
                money += off_gain
                mins = max(1, int(elapsed // 60))
                msg = f"Çevrimdışı ({mins}dk, %{offline_pct}): +TL {off_gain} kazandın!"
        last_seen_ts = time.time()
    except Exception:
        pass
def reset_game_completely():
    global shop_name, name_screen, name_draft, name_err, money, gems, day
    global sales, day_sales, day_earned, day_goal, day_goal_done, hot_items, sold_kinds
    global light_lvl, depot_lvl, cooler_lvl, light_cost, depot_cost, cooler_cost
    global offline_pct, offline_upg_tl, offline_upg_gem, branches, last_seen_ts
    global rep, clean, max_cap, mult, cap_cost, price_cost, boost_timer, is_admin
    global tab, shop_page, code_input, code_active, reset_modal, reset_input, reset_err, msg
    if os.path.exists(SAVE_PATH):
        try:
            os.remove(SAVE_PATH)
        except Exception:
            pass
    init_stocks = [8, 6, 7, 5, 4, 5, 6, 6, 9, 6, 6, 4]
    for idx, it in enumerate(items):
        it["stock"] = init_stocks[idx]
    init_costs = {
        "cashier": (18500, 14000),
        "courier": (22000, 16500),
        "manager": (28500, 21000),
        "cleaner": (15000, 11500),
    }
    for k, w in workers.items():
        w["n"] = 0
        w["lvl"] = 1
        w["cost"], w["promo_cost"] = init_costs[k]
        w["energy"] = 100.0
        w["on_break"] = False
    people.clear()
    dirts.clear()
    floats.clear()
    redeemed_codes.clear()
    sold_kinds.clear()
    shop_name = "Mahalle Marketi"
    name_draft = ""
    name_err = ""
    money = 950
    gems = 2
    day = 1
    sales = 0
    rep = 0
    clean = 100.0
    max_cap = 16
    mult = 1.15
    cap_cost = 280
    price_cost = 340
    light_lvl = 1
    depot_lvl = 1
    cooler_lvl = 1
    light_cost = 420
    depot_cost = 480
    cooler_cost = 450
    offline_pct = 15
    offline_upg_tl = 10000
    offline_upg_gem = 10
    branches = 0
    last_seen_ts = time.time()
    boost_timer = 0.0
    is_admin = False
    tab = "stock"
    shop_page = 0
    code_input = ""
    code_active = False
    reset_modal = False
    reset_input = ""
    reset_err = ""
    roll_day_events()
    sync_workers()
    for _ in range(3):
        spawn_walker()
    msg = "Oyun tamamen sıfırlandı!"
    name_screen = True


def queue_truck_order(order_list):
    global msg
    valid = [(idx, q) for idx, q in order_list if q > 0]
    if not valid:
        return
    if not truck["active"]:
        truck["active"] = True
        truck["x"] = float(VW + 52)
        truck["y"] = float(FRT_TOP - 12)
        truck["phase"] = "arrive"
        truck["wait"] = 0.0
        truck["pending"] = list(valid)
    else:
        truck["pending"].extend(valid)
    total_q = sum(q for _, q in valid)
    msg = f"Depo siparişi çıktı ({total_q} ürün) — Kamyonet geliyor!"


def apply_supporter_code(raw_code):
    global money, gems, is_admin, msg, tab
    c = raw_code.strip()
    if not c:
        msg = "Önce bir kod yaz."
        return
    if c == "Madmin":
        is_admin = True
        money += 500000
        gems += 60
        msg = "Admin modu aktif edildi! (+TL 500.000 & +60 Elmas)"
        tab = "settings"
        save_game(show_msg=False)
        return
    up = c.upper()
    if up in redeemed_codes:
        msg = "Bu kod zaten kullanıldı!"
        return
    rewards = {
        "MARKET100": (350, 2, "Kod aktif: +350 TL ve +2 Elmas!"),
        "ELMAS5": (0, 3, "Kod aktif: +3 Elmas eklendi!"),
        "KASA500": (650, 1, "Kod aktif: +650 TL ve +1 Elmas!"),
    }
    if up in rewards:
        dm, dg, text = rewards[up]
        money += dm
        gems += dg
        redeemed_codes.add(up)
        msg = text
        save_game(show_msg=False)
    else:
        msg = "Kod bulunamadı."


load_game()
apply_music()


def sell_price(it, idx=None):
    mgr_bonus = 1.0 + workers["manager"]["n"] * 0.14 + (workers["manager"]["lvl"] - 1) * 0.10
    gem_boost = 1.35 if boost_timer > 0 else 1.0
    hot_bonus = 1.25 if (idx is not None and idx in hot_items) else 1.0
    var_bonus = 1.0 + len(sold_kinds) * 0.02
    cold_bonus = (1.0 + (cooler_lvl - 1) * 0.12) if (it.get("cold") and cooler_lvl > 1) else 1.0
    branch_bonus = 1.0 + branches * 0.08
    return max(it["buy"] + 3, round(it["sell"] * mult * mgr_bonus * gem_boost * hot_bonus * var_bonus * cold_bonus * branch_bonus))


def add_float(x, y, text, col=(74, 222, 128)):
    floats.append({"x": x, "y": y, "text": text, "col": col, "life": 1.15})
def draw_icon(idx, cx, cy, s=1.0):
    x, y = int(cx), int(cy)
    r = lambda v: max(1, int(v * s))
    if idx == 0:
        pygame.draw.rect(virtual_surf, (217, 119, 6), (x - r(11), y - r(5), r(22), r(11)), border_radius=r(5))
        pygame.draw.rect(virtual_surf, (251, 191, 36), (x - r(9), y - r(4), r(18), r(4)), border_radius=r(2))
    elif idx == 1:
        pygame.draw.rect(virtual_surf, (241, 245, 249), (x - r(7), y - r(7), r(14), r(16)), border_radius=r(3))
        pygame.draw.rect(virtual_surf, (14, 165, 233), (x - r(7), y - r(1), r(14), r(5)))
        pygame.draw.rect(virtual_surf, (56, 189, 248), (x - r(4), y - r(10), r(8), r(4)))
    elif idx == 2:
        pygame.draw.circle(virtual_surf, RED, (x - r(3), y + r(1)), r(6))
        pygame.draw.circle(virtual_surf, (220, 38, 38), (x + r(3), y + r(1)), r(6))
        pygame.draw.ellipse(virtual_surf, GREEN, (x + r(1), y - r(10), r(7), r(4)))
    elif idx == 3:
        pygame.draw.ellipse(virtual_surf, (254, 243, 199), (x - r(7), y - r(9), r(14), r(18)))
        pygame.draw.ellipse(virtual_surf, (217, 119, 6), (x - r(7), y - r(9), r(14), r(18)), max(1, r(1.5)))
    elif idx == 4:
        pts = [(x - r(10), y + r(7)), (x + r(10), y + r(7)), (x + r(6), y - r(7))]
        pygame.draw.polygon(virtual_surf, GOLD, pts)
        pygame.draw.circle(virtual_surf, (202, 138, 4), (x, y + r(2)), r(2))
    elif idx == 5:
        pygame.draw.rect(virtual_surf, (120, 53, 15), (x - r(9), y - r(8), r(18), r(16)), border_radius=r(3))
        pygame.draw.rect(virtual_surf, RED, (x - r(9), y - r(8), r(18), r(5)), border_radius=r(2))
    elif idx == 6:
        pygame.draw.circle(virtual_surf, (180, 83, 9), (x, y), r(8), max(2, r(3.5)))
        pygame.draw.circle(virtual_surf, GOLD, (x, y), r(8), max(1, r(1.5)))
    elif idx == 7:
        pygame.draw.circle(virtual_surf, (220, 38, 38), (x, y + r(1)), r(7))
        pygame.draw.line(virtual_surf, GREEN, (x, y - r(6)), (x - r(3), y - r(2)), max(1, r(2)))
        pygame.draw.line(virtual_surf, GREEN, (x, y - r(6)), (x + r(3), y - r(2)), max(1, r(2)))
    elif idx == 8:
        pygame.draw.rect(virtual_surf, (56, 189, 248), (x - r(6), y - r(6), r(12), r(15)), border_radius=r(3))
        pygame.draw.rect(virtual_surf, (2, 132, 199), (x - r(6), y + r(1), r(12), r(8)), border_radius=r(2))
        pygame.draw.rect(virtual_surf, TXT, (x - r(4), y - r(9), r(8), r(3)))
    elif idx == 9:
        pygame.draw.arc(virtual_surf, GOLD, (x - r(10), y - r(8), r(20), r(16)), 3.3, 5.9, max(2, r(4)))
    elif idx == 10:
        pygame.draw.circle(virtual_surf, (249, 115, 22), (x, y), r(7))
        pygame.draw.ellipse(virtual_surf, GREEN, (x + r(1), y - r(9), r(6), r(3)))
    else:
        pygame.draw.circle(virtual_surf, (22, 163, 74), (x, y), r(8))
        pygame.draw.line(virtual_surf, (21, 128, 61), (x - r(3), y - r(6)), (x - r(3), y + r(6)), max(1, r(1.5)))
        pygame.draw.line(virtual_surf, (21, 128, 61), (x + r(3), y - r(6)), (x + r(3), y + r(6)), max(1, r(1.5)))


def make_person(role, x, y, vip=False, hurry=False):
    col = random.choice(SHIRTS)
    if role in workers:
        col = workers[role]["col"]
    elif vip:
        col = (234, 179, 8)
    elif hurry:
        col = (239, 68, 68)
    spd = 72.0 if role in ("courier", "cleaner") else (40.0 if role == "passerby" else 48.0)
    if hurry and role in ("passerby", "cust"):
        spd *= 1.22
    if role in workers:
        spd += (workers[role]["lvl"] - 1) * 7.0
    return {
        "role": role, "x": float(x), "y": float(y), "tx": float(x), "ty": float(y),
        "spd": spd, "skin": random.choice(SKINS), "col": col, "dir": 1,
        "ph": random.uniform(0, 6.28), "st": "walk" if role == "passerby" else "idle",
        "wait": 0.0, "cart": [], "ci": 0, "shop": False, "sx": float(DOOR_X), "vip": vip, "hurry": hurry,
    }


def sync_workers():
    others = [p for p in people if p["role"] not in workers]
    added = []
    for i in range(workers["cashier"]["n"]):
        added.append(make_person("cashier", KASA_X - 16, KASA_Y - 8 + i * 18))
    for i in range(workers["manager"]["n"]):
        added.append(make_person("manager", FRT_L + 115 + i * 22, FRT_TOP + 20))
    for i in range(workers["courier"]["n"]):
        added.append(make_person("courier", FRT_R - 46, FRT_BOT - 18))
    for i in range(workers["cleaner"]["n"]):
        added.append(make_person("cleaner", DOOR_X + 34, FRT_BOT - 18))
    people[:] = others + added


def spawn_walker():
    left = random.random() < 0.55
    x = 16.0 if left else float(VW - 16)
    y = float(FRT_TOP - 8)
    roll = random.random()
    vip = roll < 0.13
    hurry = (not vip) and (roll < 0.32)
    p = make_person("passerby", x, y, vip=vip, hurry=hurry)
    p["dir"] = 1 if left else -1
    p["tx"] = float(VW - 14 if left else 14)
    p["ty"] = y
    c_fac = 0.45 + (clean / 100.0) * 0.55 + (calc_popularity() / 100.0) * 0.25
    r_fac = min(0.28, rep * 0.004)
    if random.random() < min(0.88, (0.40 + r_fac) * c_fac):
        p["shop"] = True
        hot_choices = [i for i in hot_items if items[i]["stock"] > 0]
        if hot_choices and random.random() < 0.55:
            sh = stalls[random.choice(hot_choices)]
            p["sx"] = float(sh["x"])
        else:
            p["sx"] = random.uniform(145, 390)
    people.append(p)
def fill_cart(c):
    avail = [i for i, it in enumerate(items) if it["stock"] > 0]
    if not avail:
        return False
    hot_avail = [i for i in avail if i in hot_items]
    cart = []
    count_pick = 1 if c.get("hurry") else random.randint(1, 2)
    for _ in range(min(len(avail), count_pick)):
        idx = random.choice(hot_avail) if (hot_avail and random.random() < 0.5) else random.choice(avail)
        q = min(items[idx]["stock"], 1 if c.get("hurry") else random.randint(1, 2))
        ex = next((x for x in cart if x["id"] == idx), None)
        if ex:
            ex["q"] = min(items[idx]["stock"], ex["q"] + q)
        else:
            cart.append({"id": idx, "q": q})
    c["cart"] = cart
    c["ci"] = 0
    return len(cart) > 0


def pay(c):
    global money, gems, sales, day_sales, day_earned, day_goal_done, rep, clean, day, msg
    got = 0
    cnt = 0
    for row in c["cart"]:
        it = items[row["id"]]
        q = min(it["stock"], row["q"])
        if q > 0:
            it["stock"] -= q
            got += q * sell_price(it, row["id"])
            cnt += q
            sold_kinds.add(row["id"])
    if got > 0:
        money += got
        sales += cnt
        day_sales += cnt
        day_earned += got
        rep += 1
        if AUDIO_OK and chime_snd and music_on:
            try:
                chime_snd.play()
            except Exception:
                pass
        clean = max(15.0, round(clean - max(0.3, 1.4 - workers["cleaner"]["n"] * 0.35), 1))
        if random.random() < 0.36 and len(dirts) < 10:
            dirts.append({
                "x": random.uniform(FRT_L + 75, FRT_R - 55),
                "y": random.uniform(FRT_TOP + 26, FRT_BOT - 20),
                "r": random.uniform(7, 11),
            })
        if (not day_goal_done) and day_sales >= day_goal:
            day_goal_done = True
            bonus_tl = 160 + day * 25
            money += bonus_tl
            if random.random() < 0.22:
                gems += 1
                add_float(KASA_X + 24, KASA_Y - 46, f"Hedef! +{bonus_tl} TL & Elmas", GOLD)
                msg = f"Gün {day} hedefi tamamlandı! +{bonus_tl} TL ve +1 Elmas!"
            else:
                add_float(KASA_X + 24, KASA_Y - 46, f"Hedef! +{bonus_tl} TL", GOLD)
                msg = f"Gün {day} hedefi tamamlandı! +{bonus_tl} TL ödül!"
        elif c.get("vip") and random.random() < 0.16:
            gems += 1
            add_float(KASA_X + 20, KASA_Y - 38, "VIP +1 Elmas!", DIAMOND)
            msg = "Özel müşteri şans eseri 1 Elmas bıraktı!"
        add_float(KASA_X + 14, KASA_Y - 20, f"+{got} TL")
        if sales % 36 == 0:
            prev_day = day
            prev_sales = day_sales
            prev_earned = day_earned
            day += 1
            roll_day_events()
            h_names = f"{items[hot_items[0]]['name']} & {items[hot_items[1]]['name']}"
            msg = f"Gün {prev_day} Özet: {prev_sales} satış, +{prev_earned} TL | Gün {day}: {h_names} revaçta!"
    c["st"] = "exit"
    c["ty"] = float(FRT_TOP - 8)
    c["tx"] = float(VW - 14 if c["dir"] > 0 else 14)


def walk_to(p, tx, ty, dt):
    dx, dy = tx - p["x"], ty - p["y"]
    d = math.hypot(dx, dy)
    if d < 2.5:
        p["x"], p["y"] = tx, ty
        return True
    step = min(d, p["spd"] * dt)
    p["x"] = max(12.0, min(float(VW - 12), p["x"] + (dx / d) * step))
    p["y"] = max(float(BLD_TOP + 6), min(float(FRT_BOT - 8), p["y"] + (dy / d) * step))
    if abs(dx) > 0.5:
        p["dir"] = 1 if dx >= 0 else -1
    p["ph"] += dt * 10.0
    return False


def worker_active(k):
    w = workers[k]
    return w["n"] > 0 and not w["on_break"] and w["energy"] > 0


def update_truck(dt):
    global msg
    if not truck["active"]:
        return
    if truck["phase"] == "arrive":
        truck["x"] -= 95.0 * dt
        if truck["x"] <= truck["target_x"]:
            truck["x"] = truck["target_x"]
            truck["phase"] = "unload"
            truck["wait"] = 1.1
    elif truck["phase"] == "unload":
        truck["wait"] -= dt
        if truck["wait"] <= 0.0:
            delivered = 0
            for idx, q in truck["pending"]:
                space = max_cap - items[idx]["stock"]
                add_q = min(space, q)
                if add_q > 0:
                    items[idx]["stock"] += add_q
                    delivered += add_q
                    sh = stalls[idx]
                    add_float(sh["x"], sh["y"] - 14, f"+{add_q}", GREEN)
            truck["pending"].clear()
            if delivered > 0:
                msg = f"Depo kamyoneti {delivered} ürün teslim etti!"
            truck["phase"] = "leave"
    elif truck["phase"] == "leave":
        truck["x"] += 105.0 * dt
        if truck["x"] >= VW + 60:
            truck["active"] = False


def update(dt):
    global t_spawn, t_courier, t_cleaner, t_branch, t_autosave, money, clean, boost_timer, msg
    if name_screen or reset_modal:
        return
    t_autosave += dt
    if t_autosave >= 10.0:
        t_autosave = 0.0
        save_game(show_msg=False)
    if branches > 0:
        t_branch += dt
        if t_branch >= 12.0:
            t_branch = 0.0
            b_inc = sum(BRANCH_TIERS[i][3] for i in range(min(branches, len(BRANCH_TIERS))))
            if branches > len(BRANCH_TIERS):
                b_inc += (branches - len(BRANCH_TIERS)) * 8500
            money += b_inc
            add_float(VW // 2, FRT_TOP + 24, f"+TL {b_inc} Bayi Geliri", GOLD)
    if boost_timer > 0:
        boost_timer = max(0.0, boost_timer - dt)
    update_truck(dt)
    for k, w in workers.items():
        if w["n"] > 0 and not w["on_break"]:
            drain = max(1.0, (2.2 - (w["lvl"] - 1) * 0.30)) * dt
            w["energy"] = max(0.0, w["energy"] - drain)
            if w["energy"] <= 0.0:
                w["on_break"] = True
                msg = f"{w['name']} yoruldu ve mola istiyor!"
    t_spawn += dt
    if t_spawn >= max(1.8, 3.5 - rep * 0.010) and len(people) < 20:
        t_spawn = 0.0
        spawn_walker()
    if worker_active("courier"):
        t_courier += dt
        speed_bonus = 1.0 + (workers["courier"]["lvl"] - 1) * 0.25
        if t_courier >= max(1.6, (5.5 / workers["courier"]["n"]) / speed_bonus):
            t_courier = 0.0
            lows = sorted([it for it in items if it["stock"] < max(3, int(max_cap * 0.35))], key=lambda x: x["stock"])
            if lows:
                it = lows[0]
                q = min(3, max_cap - it["stock"], int(money // it["buy"]))
                if q > 0:
                    money -= q * it["buy"]
                    it["stock"] += q
                    sh = stalls[items.index(it)]
                    add_float(sh["x"], sh["y"] - 16, f"+{q} {it['name']}", BLUE)
    if worker_active("cleaner"):
        t_cleaner += dt
        speed_bonus = 1.0 + (workers["cleaner"]["lvl"] - 1) * 0.25
        if t_cleaner >= max(1.3, (4.0 / workers["cleaner"]["n"]) / speed_bonus):
            t_cleaner = 0.0
            if dirts:
                dirts.pop(0)
            if clean < 100.0:
                clean = min(100.0, round(clean + 4.5 * workers["cleaner"]["n"], 1))
    if worker_active("cashier"):
        w_cust = next((p for p in people if p["role"] == "cust" and p["st"] == "pay"), None)
        if w_cust:
            w_cust["wait"] += dt
            speed_bonus = 1.0 + (workers["cashier"]["lvl"] - 1) * 0.25
            if w_cust["wait"] >= max(0.55, (1.8 - (workers["cashier"]["n"] - 1) * 0.3) / speed_bonus):
                pay(w_cust)
    for i in range(len(people) - 1, -1, -1):
        p = people[i]
        r = p["role"]
        if r == "passerby":
            if p["shop"] and abs(p["x"] - p["sx"]) < 6:
                p["shop"] = False
                if fill_cart(p):
                    p["role"] = "cust"
                    p["st"] = "go_stall"
                    sh = stalls[p["cart"][0]["id"]]
                    p["tx"], p["ty"] = float(sh["x"]), float(min(FRT_BOT - 10, sh["y"] + 20))
                    continue
            reached = walk_to(p, p["tx"], p["ty"], dt)
            if reached or p["x"] <= 14.0 or p["x"] >= VW - 14.0:
                people.pop(i)
        elif r == "cust":
            st = p["st"]
            if st == "go_stall":
                if walk_to(p, p["tx"], p["ty"], dt):
                    p["st"] = "look"
                    p["wait"] = 0.45 if p.get("hurry") else 0.75
            elif st == "look":
                p["wait"] -= dt
                if p["wait"] <= 0:
                    p["ci"] += 1
                    if p["ci"] < len(p["cart"]):
                        sh = stalls[p["cart"][p["ci"]]["id"]]
                        p["tx"], p["ty"] = float(sh["x"]), float(min(FRT_BOT - 10, sh["y"] + 20))
                        p["st"] = "go_stall"
                    else:
                        p["st"] = "go_kasa"
                        p["tx"], p["ty"] = float(KASA_X + 18), float(KASA_Y + 6)
                        p["wait"] = 0.0
            elif st == "go_kasa":
                if walk_to(p, p["tx"], p["ty"], dt):
                    p["st"] = "pay"
                    p["wait"] = 0.0
            elif st == "pay":
                if not worker_active("cashier"):
                    p["wait"] += dt
                    limit_w = 1.5 if p.get("hurry") else 2.2
                    if p["wait"] >= limit_w:
                        pay(p)
            elif st == "exit":
                p["y"] = float(FRT_TOP - 8)
                ex = float(VW - 14 if p["dir"] > 0 else 14)
                if walk_to(p, ex, p["y"], dt):
                    people.pop(i)
        elif r == "cashier":
            w_cust = next((c for c in people if c["role"] == "cust" and c["st"] == "pay"), None)
            if w_cust and worker_active("cashier"):
                walk_to(p, float(KASA_X - 14), float(KASA_Y + 4), dt)
            else:
                walk_to(p, float(KASA_X - 18), float(KASA_Y - 8), dt)
        elif r == "courier" and worker_active("courier"):
            if truck["active"] and truck["phase"] in ("arrive", "unload"):
                walk_to(p, float(VW - 76), float(FRT_TOP + 16), dt)
            else:
                low = next((it for it in items if it["stock"] < 3), None)
                if low:
                    sh = stalls[items.index(low)]
                    walk_to(p, sh["x"] + 8, min(FRT_BOT - 10, sh["y"] + 18), dt)
                else:
                    walk_to(p, FRT_L + 160 + math.sin(pygame.time.get_ticks() * 0.002) * 45, FRT_BOT - 24, dt)
        elif r == "cleaner" and worker_active("cleaner"):
            if dirts:
                walk_to(p, dirts[0]["x"], dirts[0]["y"], dt)
            else:
                walk_to(p, DOOR_X + 60 + math.cos(pygame.time.get_ticks() * 0.0018) * 35, FRT_BOT - 20, dt)
        elif r == "manager" and worker_active("manager"):
            walk_to(p, FRT_L + 125 + math.sin(pygame.time.get_ticks() * 0.0015) * 40, FRT_TOP + 22, dt)
    for i in range(len(floats) - 1, -1, -1):
        floats[i]["y"] -= 22 * dt
        floats[i]["life"] -= dt
        if floats[i]["life"] <= 0:
            floats.pop(i)
def draw_person(p):
    bob = abs(math.sin(p["ph"])) * 2.5
    x, y = int(p["x"]), int(p["y"])
    pygame.draw.ellipse(virtual_surf, (71, 85, 105), (x - 8, y - 1, 16, 6))
    sw = int(math.sin(p["ph"]) * 4)
    pygame.draw.line(virtual_surf, PANEL, (x - 3, y - 6), (x - 3 + sw, y), 3)
    pygame.draw.line(virtual_surf, PANEL, (x + 3, y - 6), (x + 3 - sw, y), 3)
    pygame.draw.rect(virtual_surf, p["col"], (x - 7, int(y - 17 - bob), 14, 12), border_radius=4)
    pygame.draw.circle(virtual_surf, p["skin"], (x, int(y - 22 - bob)), 6)
    ex = x + p["dir"] * 2
    pygame.draw.rect(virtual_surf, BG, (ex - 2, int(y - 23 - bob), 2, 2))
    pygame.draw.rect(virtual_surf, BG, (ex + 2, int(y - 23 - bob), 2, 2))
    if p.get("vip"):
        pygame.draw.polygon(virtual_surf, GOLD, [(x - 5, int(y - 28 - bob)), (x, int(y - 34 - bob)), (x + 5, int(y - 28 - bob))])
    elif p.get("hurry"):
        pygame.draw.line(virtual_surf, RED, (x, int(y - 34 - bob)), (x, int(y - 30 - bob)), 2)
        pygame.draw.circle(virtual_surf, RED, (x, int(y - 28 - bob)), 1)
    if p["role"] == "cust" and p["st"] == "pay":
        if p.get("vip"):
            draw_diamond(x, int(y - 36 - bob), 4, DIAMOND)
        else:
            pygame.draw.circle(virtual_surf, GOLD, (x, int(y - 35 - bob)), 4)
    if p["role"] in workers:
        w = workers[p["role"]]
        en_r = max(0.0, min(1.0, w["energy"] / 100.0))
        bar_w = 20
        bx = x - bar_w // 2
        by = int(y - 33 - bob)
        pygame.draw.rect(virtual_surf, BG, (bx - 1, by - 1, bar_w + 2, 6), border_radius=2)
        bcol = RED if w["on_break"] or en_r < 0.25 else (GOLD if en_r < 0.6 else GREEN)
        pygame.draw.rect(virtual_surf, bcol, (bx, by, int(bar_w * en_r), 4), border_radius=2)
        if w["on_break"]:
            m_lbl = F_XS.render("MOLA", True, RED)
            virtual_surf.blit(m_lbl, (x - m_lbl.get_width() // 2, by - 12))


def draw_truck():
    if not truck["active"]:
        return
    tx, ty = int(truck["x"]), int(truck["y"])
    pygame.draw.rect(virtual_surf, (241, 245, 249), (tx - 26, ty - 14, 32, 16), border_radius=3)
    pygame.draw.rect(virtual_surf, AMBER, (tx - 26, ty - 14, 32, 16), 2, border_radius=3)
    pygame.draw.rect(virtual_surf, BLUE, (tx + 6, ty - 10, 14, 12), border_radius=2)
    pygame.draw.circle(virtual_surf, BG, (tx - 16, ty + 3), 4)
    pygame.draw.circle(virtual_surf, BG, (tx + 12, ty + 3), 4)


def sky_color_for_day():
    prog = (day_sales % 36) / 36.0
    if prog < 0.55:
        return (125, 211, 252)
    if prog < 0.85:
        return (147, 197, 253)
    return (251, 146, 60)


def draw_scene():
    sky = sky_color_for_day()
    pygame.draw.rect(virtual_surf, sky, (0, 38, VW, BLD_TOP - 38))
    pygame.draw.circle(virtual_surf, GOLD, (VW - 58, 46), 11)
    pygame.draw.ellipse(virtual_surf, TXT, (64, 41, 32, 9))
    pygame.draw.ellipse(virtual_surf, TXT, (76, 39, 20, 8))
    pygame.draw.ellipse(virtual_surf, TXT, (238, 42, 26, 8))
    pygame.draw.rect(virtual_surf, (241, 245, 249), (BLD_L, BLD_TOP, BLD_R - BLD_L, BLD_BOT - BLD_TOP))
    pygame.draw.rect(virtual_surf, BG, (BLD_L, BLD_TOP, BLD_R - BLD_L, BLD_BOT - BLD_TOP), 2)
    sign_w = max(150, min(210, len(shop_name) * 10 + 24))
    pygame.draw.rect(virtual_surf, (22, 101, 52), (BLD_L + 12, BLD_TOP + 6, sign_w, 24), border_radius=6)
    pygame.draw.rect(virtual_surf, GOLD, (BLD_L + 12, BLD_TOP + 6, sign_w, 24), 2, border_radius=6)
    virtual_surf.blit(F_MD.render(shop_name.upper(), True, GOLD), (BLD_L + 20, BLD_TOP + 11))
    win_start = BLD_L + sign_w + 16
    win_fill = (254, 249, 195) if light_lvl >= 2 else (186, 230, 253)
    for idx in range(3):
        wx = win_start + idx * 60
        if wx + 50 < BLD_R - 8:
            pygame.draw.rect(virtual_surf, win_fill, (wx, BLD_TOP + 10, 50, 36), border_radius=4)
            pygame.draw.line(virtual_surf, BORDER, (wx + 25, BLD_TOP + 10), (wx + 25, BLD_TOP + 46), 1)
            pygame.draw.rect(virtual_surf, GOLD if light_lvl >= 3 else BORDER, (wx, BLD_TOP + 10, 50, 36), 2, border_radius=4)
    pygame.draw.rect(virtual_surf, (120, 53, 15), (DOOR_X - 16, BLD_TOP + 46, 32, 46), border_radius=3)
    pygame.draw.circle(virtual_surf, GOLD, (DOOR_X + 10, BLD_TOP + 70), 2)
    for i in range((BLD_R - BLD_L) // 18):
        pygame.draw.rect(virtual_surf, RED if i % 2 == 0 else TXT, (BLD_L + i * 18, BLD_BOT - 18, 18, 18))
    floor_col = (241, 245, 249) if light_lvl >= 2 else (226, 232, 240)
    pygame.draw.rect(virtual_surf, floor_col, (FRT_L, FRT_TOP, FRT_R - FRT_L, FRT_BOT - FRT_TOP))
    for gx in range(FRT_L + 28, FRT_R, 28):
        pygame.draw.line(virtual_surf, (203, 213, 225), (gx, FRT_TOP + 2), (gx, FRT_BOT - 2), 1)
    for gy in range(FRT_TOP + 28, FRT_BOT, 28):
        pygame.draw.line(virtual_surf, (203, 213, 225), (FRT_L + 2, gy), (FRT_R - 2, gy), 1)
    pygame.draw.rect(virtual_surf, GOLD if light_lvl >= 2 else AMBER, (FRT_L, FRT_TOP, FRT_R - FRT_L, FRT_BOT - FRT_TOP), 2)
    pygame.draw.rect(virtual_surf, (146, 64, 14), (KASA_X - 14, KASA_Y - 8, 28, 24), border_radius=4)
    pygame.draw.rect(virtual_surf, GREEN, (KASA_X - 9, KASA_Y - 14, 14, 6), border_radius=2)
    pygame.draw.rect(virtual_surf, GOLD, (KASA_X - 6, KASA_Y - 12, 8, 2))
    for d in dirts:
        pygame.draw.ellipse(virtual_surf, (146, 110, 62), (int(d["x"] - d["r"]), int(d["y"] - d["r"] * 0.5), int(d["r"] * 2), int(d["r"])))
    for sh in stalls:
        it = items[sh["id"]]
        rx, ry, rw, rh = sh["x"] - sh["w"] // 2, sh["y"] - sh["h"] // 2, sh["w"], sh["h"]
        is_hot = sh["id"] in hot_items
        b_col = RED if it["stock"] == 0 else (GOLD if is_hot else (BLUE if (it.get("cold") and cooler_lvl > 1) else it["col"]))
        pygame.draw.rect(virtual_surf, PANEL, (rx, ry, rw, rh), border_radius=6)
        pygame.draw.rect(virtual_surf, b_col, (rx, ry, rw, rh), 2, border_radius=6)
        draw_icon(sh["id"], rx + 13, ry + rh // 2 - 2, 0.72)
        lbl = F_XS.render(f"x{it['stock']}", True, GOLD if is_hot and it["stock"] > 0 else (TXT if it["stock"] > 0 else RED))
        virtual_surf.blit(lbl, (rx + 25, ry + 5))
        ratio = min(1.0, it["stock"] / max(1, max_cap))
        pygame.draw.rect(virtual_surf, GREEN if it["stock"] > 0 else RED, (rx + 4, ry + rh - 6, int((rw - 8) * ratio), 3), border_radius=2)
    draw_truck()
    for p in sorted(people, key=lambda item: item["y"]):
        draw_person(p)
    for f in floats:
        ft = F_MD.render(f["text"], True, f["col"])
        virtual_surf.blit(ft, (int(f["x"] - ft.get_width() // 2), int(f["y"])))


def btn(rect, label, bg=AMBER, fg=BG, ok=True):
    pygame.draw.rect(virtual_surf, bg if ok else BORDER, rect, border_radius=8)
    t = F_SM.render(label, True, fg if ok else MUTED)
    virtual_surf.blit(t, (rect.x + (rect.w - t.get_width()) // 2, rect.y + (rect.h - t.get_height()) // 2))


def present_frame():
    screen.fill(BG)
    scaled = pygame.transform.smoothscale(virtual_surf, (int(VW * VIEW_SCALE), int(VH * VIEW_SCALE)))
    screen.blit(scaled, (int(VIEW_OX), int(VIEW_OY)))
    pygame.display.flip()


def format_kb_char(ch):
    if ch.isdigit():
        return ch
    if kb_upper:
        return "İ" if ch == "i" else ("I" if ch == "ı" else ch.upper())
    return "ı" if ch == "I" else ("i" if ch == "İ" else ch.lower())


def draw_onscreen_keyboard(top_y, box_h=154):
    rows = [
        ["q", "w", "e", "r", "t", "y", "u", "ı", "o", "p"],
        ["a", "s", "d", "f", "g", "h", "j", "k", "l", "i"],
        ["z", "x", "c", "v", "b", "n", "m", "ö", "ü", "ş"],
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
    ]
    pygame.draw.rect(virtual_surf, PANEL, (6, top_y, VW - 12, box_h), border_radius=10)
    pygame.draw.rect(virtual_surf, AMBER, (6, top_y, VW - 12, box_h), 2, border_radius=10)
    keys = []
    kw, kh, gap = 42, 26, 3
    start_x = (VW - (10 * kw + 9 * gap)) // 2
    for r_i, row in enumerate(rows):
        ky = top_y + 6 + r_i * (kh + gap)
        for c_i, raw_ch in enumerate(row):
            ch = format_kb_char(raw_ch)
            kx = start_x + c_i * (kw + gap)
            kr = pygame.Rect(kx, ky, kw, kh)
            pygame.draw.rect(virtual_surf, CARD, kr, border_radius=5)
            pygame.draw.rect(virtual_surf, BORDER, kr, 1, border_radius=5)
            kt = F_SM.render(ch, True, TXT)
            virtual_surf.blit(kt, (kr.x + (kr.w - kt.get_width()) // 2, kr.y + (kr.h - kt.get_height()) // 2))
            keys.append((kr, "char", ch))
    act_y = top_y + 6 + 4 * (kh + gap)
    case_r = pygame.Rect(14, act_y, 66, 26)
    del_r = pygame.Rect(84, act_y, 100, 26)
    clr_r = pygame.Rect(188, act_y, 96, 26)
    done_r = pygame.Rect(288, act_y, 178, 26)
    btn(case_r, "ABC" if kb_upper else "abc", BLUE if kb_upper else CARD, BG if kb_upper else TXT, True)
    btn(del_r, "Sil", RED, TXT, True)
    btn(clr_r, "Temizle", BORDER, TXT, True)
    btn(done_r, "Onayla", GREEN, BG, True)
    keys.extend([(case_r, "case", ""), (del_r, "del", ""), (clr_r, "clr", ""), (done_r, "done", "")])
    return keys


def draw_name_setup():
    virtual_surf.fill(BG)
    box = pygame.Rect(20, 70, VW - 40, 260)
    pygame.draw.rect(virtual_surf, CARD, box, border_radius=14)
    pygame.draw.rect(virtual_surf, AMBER, box, 2, border_radius=14)
    title = F_LG.render("BAKKALINA İSİM VER", True, GOLD)
    virtual_surf.blit(title, (box.x + (box.w - title.get_width()) // 2, box.y + 18))
    sub = F_XS.render("Market tabelasında görünecek ismi yaz. Uygunsuz isimler engellenir.", True, MUTED)
    virtual_surf.blit(sub, (box.x + (box.w - sub.get_width()) // 2, box.y + 46))
    inp = pygame.Rect(box.x + 16, box.y + 76, box.w - 32, 42)
    pygame.draw.rect(virtual_surf, BG, inp, border_radius=8)
    pygame.draw.rect(virtual_surf, BLUE, inp, 2, border_radius=8)
    shown = name_draft if name_draft else "Örn: Yıldız Bakkal"
    virtual_surf.blit(F_MD.render(shown, True, TXT if name_draft else MUTED), (inp.x + 12, inp.y + 12))
    if name_err:
        err_s = F_SM.render(name_err, True, RED)
        virtual_surf.blit(err_s, (box.x + (box.w - err_s.get_width()) // 2, box.y + 124))
    start_b = pygame.Rect(box.x + 16, box.y + 150, box.w - 32, 38)
    def_b = pygame.Rect(box.x + 16, box.y + 196, box.w - 32, 36)
    btn(start_b, "BAKKALI AÇ VE BAŞLA", GREEN, BG, True)
    btn(def_b, "Varsayılan: Mahalle Marketi", AMBER, BG, True)
    kb_keys = draw_onscreen_keyboard(346, 154)
    present_frame()
    return inp, start_b, def_b, kb_keys


def draw_reset_modal():
    virtual_surf.fill(BG)
    box = pygame.Rect(20, 62, VW - 40, 274)
    pygame.draw.rect(virtual_surf, CARD, box, border_radius=14)
    pygame.draw.rect(virtual_surf, RED, box, 2, border_radius=14)
    title = F_LG.render("OYUNU SIFIRLA", True, RED)
    virtual_surf.blit(title, (box.x + (box.w - title.get_width()) // 2, box.y + 14))
    sub = F_XS.render("ONAYLIYORUM yaz veya aşağıdaki butona basıp sıfırla.", True, MUTED)
    virtual_surf.blit(sub, (box.x + (box.w - sub.get_width()) // 2, box.y + 40))
    inp = pygame.Rect(box.x + 16, box.y + 64, box.w - 32, 38)
    pygame.draw.rect(virtual_surf, BG, inp, border_radius=8)
    pygame.draw.rect(virtual_surf, RED, inp, 2, border_radius=8)
    shown = reset_input if reset_input else "ONAYLIYORUM"
    virtual_surf.blit(F_MD.render(shown, True, TXT if reset_input else MUTED), (inp.x + 12, inp.y + 10))
    auto_b = pygame.Rect(box.x + 16, box.y + 108, box.w - 32, 32)
    btn(auto_b, "ONAYLIYORUM YAZ", AMBER, BG, True)
    if reset_err:
        err_s = F_XS.render(reset_err, True, RED)
        virtual_surf.blit(err_s, (box.x + (box.w - err_s.get_width()) // 2, box.y + 144))
    ok_b = pygame.Rect(box.x + 16, box.y + 162, (box.w - 40) // 2, 38)
    can_b = pygame.Rect(box.x + 24 + (box.w - 40) // 2, box.y + 162, (box.w - 40) // 2, 38)
    btn(ok_b, "SIFIRLA", RED, TXT, True)
    btn(can_b, "Vazgeç", BORDER, TXT, True)
    kb_keys = draw_onscreen_keyboard(346, 154)
    present_frame()
    return auto_b, ok_b, can_b, kb_keys


def draw():
    virtual_surf.fill(BG)
    pygame.draw.rect(virtual_surf, PANEL, (0, 0, VW, 38))
    cx = 8
    draw_money_icon(cx + 6, 19, 0.92)
    m_lbl = F_SM.render(f"TL {money}", True, TXT)
    virtual_surf.blit(m_lbl, (cx + 15, 12))
    cx += 19 + m_lbl.get_width()
    draw_diamond(cx + 5, 19, 5.0, DIAMOND)
    g_lbl = F_SM.render(f"{gems}", True, TXT)
    virtual_surf.blit(g_lbl, (cx + 12, 12))
    cx += 16 + g_lbl.get_width()
    draw_calendar_icon(cx + 5, 19, 0.92)
    a_txt = " • ADM" if is_admin else ""
    d_lbl = F_XS.render(f"G{day}({day_sales}/{day_goal}) • Pop%{calc_popularity()} • Çeş%{variety_pct()} • Hij%{int(clean)}{a_txt}", True, TXT)
    virtual_surf.blit(d_lbl, (cx + 12, 13))
    draw_scene()
    pygame.draw.rect(virtual_surf, PANEL, (0, FRT_BOT + 3, VW, 24))
    virtual_surf.blit(F_SM.render(msg, True, DIAMOND if "Elmas" in msg else GOLD), (10, FRT_BOT + 9))
    ty = FRT_BOT + 31
    t_rects = {
        "stock": pygame.Rect(10, ty, 112, 32),
        "staff": pygame.Rect(126, ty, 112, 32),
        "shop": pygame.Rect(242, ty, 112, 32),
        "settings": pygame.Rect(358, ty, 112, 32),
    }
    labels = {"stock": "Tezgahlar", "staff": "İşçiler", "shop": "Büyüt & Elmas", "settings": "Ayarlar"}
    for k, r in t_rects.items():
        btn(r, labels[k], AMBER if tab == k else PANEL, BG if tab == k else TXT, True)
    acts, kb_keys = [], []
    pt = ty + 38
    code_rect = None
    if tab == "stock":
        for idx, it in enumerate(items):
            cx = 10 + (idx % 4) * 116
            cy = pt + (idx // 4) * 112
            is_hot = idx in hot_items
            pygame.draw.rect(virtual_surf, CARD, (cx, cy, 112, 104), border_radius=8)
            pygame.draw.rect(virtual_surf, GOLD if is_hot else it["col"], (cx, cy, 112, 4), border_radius=2)
            draw_icon(idx, cx + 15, cy + 18, 0.75)
            n_txt = f"{it['name']}★" if is_hot else it["name"]
            virtual_surf.blit(F_XS.render(n_txt, True, GOLD if is_hot else TXT), (cx + 28, cy + 8))
            virtual_surf.blit(F_XS.render(f"{it['stock']}/{max_cap} TL {sell_price(it, idx)}", True, MUTED), (cx + 28, cy + 22))
            b1 = pygame.Rect(cx + 6, cy + 42, 48, 26)
            b5 = pygame.Rect(cx + 58, cy + 42, 48, 26)
            o1 = it["stock"] < max_cap and money >= it["buy"]
            o5 = it["stock"] < max_cap and money >= it["buy"] * 5
            btn(b1, f"+1 TL {it['buy']}", AMBER, BG, o1)
            btn(b5, f"+5 TL {it['buy'] * 5}", GREEN, BG, o5)
            if o1:
                acts.append((b1, "b1", idx))
            if o5:
                acts.append((b5, "b5", idx))
            if is_admin:
                ad_b = pygame.Rect(cx + 6, cy + 72, 100, 24)
                btn(ad_b, "Admin +10", PURPLE, TXT, True)
                acts.append((ad_b, "adm_stock", idx))
    elif tab == "staff":
        for idx, k in enumerate(workers):
            w = workers[k]
            cx = 10 + (idx % 2) * 234
            cy = pt + (idx // 2) * 144
            pygame.draw.rect(virtual_surf, CARD, (cx, cy, 226, 134), border_radius=10)
            pygame.draw.rect(virtual_surf, w["col"], (cx, cy, 6, 134), border_radius=3)
            en_int = int(w["energy"])
            st_tag = "MOLA!" if w["on_break"] else f"Enerji %{en_int}"
            virtual_surf.blit(F_MD.render(f"{w['name']} [{w['n']}/{w['max']}] Sv.{w['lvl']}", True, TXT), (cx + 14, cy + 8))
            virtual_surf.blit(F_XS.render(f"{w['info']} • {st_tag}", True, RED if w["on_break"] or en_int < 30 else MUTED), (cx + 14, cy + 26))
            pygame.draw.rect(virtual_surf, BG, (cx + 14, cy + 42, 200, 6), border_radius=3)
            bar_c = RED if w["on_break"] or en_int < 25 else (GOLD if en_int < 60 else GREEN)
            pygame.draw.rect(virtual_surf, bar_c, (cx + 14, cy + 42, int(200 * (en_int / 100.0)), 6), border_radius=3)
            hire_b = pygame.Rect(cx + 12, cy + 54, 202, 24)
            promo_b = pygame.Rect(cx + 12, cy + 82, 98, 24)
            break_b = pygame.Rect(cx + 116, cy + 82, 98, 24)
            oh = w["n"] < w["max"] and money >= w["cost"]
            op = w["n"] > 0 and money >= w["promo_cost"]
            ob = w["n"] > 0 and (w["on_break"] or w["energy"] < 95)
            btn(hire_b, "Kadro Tam" if w["n"] >= w["max"] else f"İşe Al (TL {w['cost']})", BLUE, BG, oh)
            btn(promo_b, f"Terfi TL {w['promo_cost']}", PURPLE, TXT, op)
            btn(break_b, "Mola Ver" if not w["on_break"] else "Dinlendir", TEAL, BG, ob)
            if oh:
                acts.append((hire_b, "hire", k))
            if op:
                acts.append((promo_b, "promo", k))
            if ob:
                acts.append((break_b, "break", k))
    elif tab == "shop":
        p1_b = pygame.Rect(10, pt, 224, 24)
        p2_b = pygame.Rect(246, pt, 224, 24)
        btn(p1_b, "Market & Ekipman (1/2)", AMBER if shop_page == 0 else PANEL, BG if shop_page == 0 else TXT, True)
        btn(p2_b, f"Bayiler ({branches}) & Çevrimdışı (2/2)", GOLD if shop_page == 1 else PANEL, BG if shop_page == 1 else TXT, True)
        acts.extend([(p1_b, "shop_page", 0), (p2_b, "shop_page", 1)])
        cpt = pt + 30
        if shop_page == 0:
            all_cost = sum(it["buy"] * min(3, max_cap - it["stock"]) for it in items)
            cards = [
                (pygame.Rect(10, cpt, 226, 62), f"Kapasite: {max_cap}", f"+6 (TL {cap_cost})", AMBER, money >= cap_cost, "cap", 0),
                (pygame.Rect(244, cpt, 226, 62), f"Fiyat: x{mult:.2f}", f"Zam (TL {price_cost})", GREEN, money >= price_cost, "prc", 0),
                (pygame.Rect(10, cpt + 66, 226, 62), f"Aydınlatma Sv.{light_lvl}", f"Geliştir (TL {light_cost})", GOLD, money >= light_cost, "light", 0),
                (pygame.Rect(244, cpt + 66, 226, 62), f"Soğutucu Sv.{cooler_lvl}", f"Geliştir (TL {cooler_cost})", BLUE, money >= cooler_cost, "cooler", 0),
                (pygame.Rect(10, cpt + 132, 226, 62), f"Depo Sv.{depot_lvl} • Temizle", f"Önü Temizle / Depo (TL {depot_cost})", TEAL, True, "depot_cln", 0),
                (pygame.Rect(244, cpt + 132, 226, 62), "Toplu Sipariş", f"+3 Hepsi (TL {all_cost})", BLUE, all_cost > 0 and money >= all_cost, "all", all_cost),
                (pygame.Rect(10, cpt + 198, 226, 62), "Enerji & Mola", "Tüm İşçiler Dinç (1 Elmas)", DIAMOND, gems >= 1, "gem_rest", 0),
                (pygame.Rect(244, cpt + 198, 226, 62), "Kâr Patlaması", "30sn +%35 Gelir (2 Elmas)", GOLD, gems >= 2, "gem_boost", 0),
            ]
        else:
            b_name, b_tl, b_gem, b_inc = current_branch_cost()
            can_branch = (money >= b_tl) and (gems >= b_gem)
            can_off_upg = (offline_pct < 85) and (money >= offline_upg_tl) and (gems >= offline_upg_gem)
            cards = [
                (pygame.Rect(10, cpt, 460, 78), f"Yeni Bayi: {b_name} (+TL {b_inc}/12sn)", f"Aç (TL {b_tl} + {b_gem} Elmas)", GOLD, can_branch, "buy_branch", 0),
                (pygame.Rect(10, cpt + 86, 460, 78), f"Çevrimdışı Kazanç: %{offline_pct}", f"+%10 Oran (TL {offline_upg_tl} + {offline_upg_gem} Elmas)", DIAMOND, can_off_upg, "upg_offline", 0),
                (pygame.Rect(10, cpt + 172, 460, 78), f"Açık Bayi Sayısı: {branches} • Aktif Oran: %{offline_pct}", "Durumu Kaydet", TEAL, True, "manual_save", 0),
            ]
        for r, title, blbl, bcol, ok, act, arg in cards:
            pygame.draw.rect(virtual_surf, CARD, r, border_radius=8)
            virtual_surf.blit(F_XS.render(title, True, TXT), (r.x + 10, r.y + 6))
            if act in ("gem_rest", "gem_boost", "buy_branch", "upg_offline"):
                draw_diamond(r.x + r.w - 16, r.y + 12, 5, DIAMOND if act in ("gem_rest", "upg_offline") else GOLD)
            sb = pygame.Rect(r.x + 10, r.y + 24, r.w - 20, 32 if r.h < 70 else 42)
            btn(sb, blbl, bcol, BG, ok)
            if ok:
                acts.append((sb, act, arg))
    else:
        mus_card = pygame.Rect(10, pt, 460, 96)
        pygame.draw.rect(virtual_surf, CARD, mus_card, border_radius=10)
        virtual_surf.blit(F_SM.render(f"Müzik ({selected_track + 1}/5)",  True, TXT), (18, pt + 6))
        toggle_b = pygame.Rect(342, pt + 4, 120, 22)
        btn(toggle_b, "AÇIK" if music_on else "KAPALI", GREEN if music_on else BORDER, BG if music_on else TXT, True)
        acts.append((toggle_b, "music_toggle", 0))
        for t_idx, (t_title, _, _, _) in enumerate(TRACKS):
            col_i, row_i = t_idx % 2, t_idx // 2
            tb = pygame.Rect(18 + col_i * 224, pt + 28 + row_i * 22, 214, 19)
            is_sel = (t_idx == selected_track)
            btn(tb, f"{t_idx + 1}. {t_title}", GOLD if is_sel else PANEL, BG if is_sel else TXT, True)
            acts.append((tb, "select_track", t_idx))
        save_card = pygame.Rect(10, pt + 100, 460, 36)
        pygame.draw.rect(virtual_surf, CARD, save_card, border_radius=10)
        virtual_surf.blit(F_XS.render("Oto-kayıt her 10 sn sessiz çalışır.", True, MUTED), (20, pt + 112))
        man_b = pygame.Rect(284, pt + 104, 176, 28)
        btn(man_b, "Manuel Kaydet", TEAL, BG, True)
        acts.append((man_b, "manual_save", 0))
        c_card = pygame.Rect(10, pt + 140, 460, 62)
        pygame.draw.rect(virtual_surf, CARD, c_card, border_radius=10)
        virtual_surf.blit(F_SM.render("Kod Girişi", True, GOLD), (20, c_card.y + 4))
        code_rect = pygame.Rect(20, c_card.y + 22, 304, 32)
        pygame.draw.rect(virtual_surf, BG, code_rect, border_radius=8)
        pygame.draw.rect(virtual_surf, AMBER if code_active else BORDER, code_rect, 2, border_radius=8)
        shown = code_input if code_input else "Klavyeyi açmak için dokun..."
        virtual_surf.blit(F_SM.render(shown, True, TXT if code_input else MUTED), (code_rect.x + 10, code_rect.y + 9))
        ok_b = pygame.Rect(332, c_card.y + 22, 128, 32)
        btn(ok_b, "Onayla", GREEN, BG, True)
        acts.append((ok_b, "redeem", 0))
        rst_b = pygame.Rect(10, pt + 206, 460, 30)
        btn(rst_b, "OYUNU SIFIRLA", RED, TXT, True)
        acts.append((rst_b, "open_reset", 0))
        if is_admin:
            adm_b1 = pygame.Rect(10, pt + 240, 150, 26)
            adm_b2 = pygame.Rect(165, pt + 240, 150, 26)
            adm_b3 = pygame.Rect(320, pt + 240, 150, 26)
            btn(adm_b1, "+TL 500K & +50 Elmas", GOLD, BG, True)
            btn(adm_b2, "Tüm Stok Full", GREEN, BG, True)
            btn(adm_b3, "İşçiler Full & Sv.3", PURPLE, TXT, True)
            acts.extend([(adm_b1, "adm_rich", 0), (adm_b2, "adm_full_stock", 0), (adm_b3, "adm_staff", 0)])
        if code_active:
            kb_keys = draw_onscreen_keyboard(FRT_BOT + 31, 150)
    present_frame()
    return t_rects, acts, code_rect, kb_keys
def handle_kb_press(k_type, ch, target):
    global name_draft, name_err, code_input, code_active, kb_upper, reset_input, reset_err
    if k_type == "case":
        kb_upper = not kb_upper
        return
    if target == "name":
        if k_type == "char" and len(name_draft) < 18:
            name_draft += ch
            name_err = ""
        elif k_type == "del":
            name_draft = name_draft[:-1]
            name_err = ""
        elif k_type == "clr":
            name_draft = ""
            name_err = ""
    elif target == "reset":
        if k_type == "char" and len(reset_input) < 15:
            reset_input += ch
            reset_err = ""
        elif k_type == "del":
            reset_input = reset_input[:-1]
            reset_err = ""
        elif k_type == "clr":
            reset_input = ""
            reset_err = ""
        elif k_type == "done":
            if reset_input.strip() == "ONAYLIYORUM":
                reset_game_completely()
            else:
                reset_err = "Tam olarak ONAYLIYORUM yazmalısın!"
    else:
        if k_type == "char" and len(code_input) < 20:
            code_input += ch
        elif k_type == "del":
            code_input = code_input[:-1]
        elif k_type == "clr":
            code_input = ""
        elif k_type == "done":
            apply_supporter_code(code_input)
            code_input = ""
            code_active = False


sync_workers()
for _ in range(3):
    spawn_walker()

while True:
    dt = min(0.05, clock.tick(60) / 1000.0)
    if name_screen:
        inp_r, start_r, def_r, kb_keys = draw_name_setup()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                save_game(show_msg=False)
                pygame.quit()
                sys.exit()
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_RETURN:
                    ok, res = validate_shop_name(name_draft)
                    if ok:
                        shop_name = res
                        name_screen = False
                        save_game(show_msg=False)
                    else:
                        name_err = res
                elif ev.key == pygame.K_BACKSPACE:
                    name_draft = name_draft[:-1]
                    name_err = ""
                else:
                    if ev.unicode and ev.unicode.isprintable() and len(name_draft) < 18:
                        name_draft += ev.unicode
                        name_err = ""
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = screen_to_virtual(*ev.pos)
                kb_hit = False
                for kr, kt, kch in kb_keys:
                    if kr.collidepoint(mx, my):
                        handle_kb_press(kt, kch, "name")
                        kb_hit = True
                        break
                if not kb_hit:
                    if start_r.collidepoint(mx, my):
                        ok, res = validate_shop_name(name_draft)
                        if ok:
                            shop_name = res
                            name_screen = False
                            save_game(show_msg=False)
                        else:
                            name_err = res
                    elif def_r.collidepoint(mx, my):
                        shop_name = "Mahalle Marketi"
                        name_screen = False
                        save_game(show_msg=False)
        continue
    if reset_modal:
        auto_r, ok_r, can_r, kb_keys = draw_reset_modal()
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_RETURN:
                    if reset_input.strip() == "ONAYLIYORUM":
                        reset_game_completely()
                    else:
                        reset_err = "Tam olarak ONAYLIYORUM yazmalısın!"
                elif ev.key == pygame.K_BACKSPACE:
                    reset_input = reset_input[:-1]
                    reset_err = ""
                elif ev.key == pygame.K_ESCAPE:
                    reset_modal = False
                    reset_input = ""
                    reset_err = ""
                else:
                    if ev.unicode and ev.unicode.isprintable() and len(reset_input) < 15:
                        reset_input += ev.unicode
                        reset_err = ""
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = screen_to_virtual(*ev.pos)
                kb_hit = False
                for kr, kt, kch in kb_keys:
                    if kr.collidepoint(mx, my):
                        handle_kb_press(kt, kch, "reset")
                        kb_hit = True
                        break
                if not kb_hit:
                    if auto_r.collidepoint(mx, my):
                        reset_input = "ONAYLIYORUM"
                        reset_err = ""
                    elif ok_r.collidepoint(mx, my):
                        if reset_input.strip() == "ONAYLIYORUM":
                            reset_game_completely()
                        else:
                            reset_err = "Tam olarak ONAYLIYORUM yazmalısın!"
                    elif can_r.collidepoint(mx, my):
                        reset_modal = False
                        reset_input = ""
                        reset_err = ""
        continue
    t_rects, acts, code_rect, kb_keys = draw()
    for ev in pygame.event.get():
        if ev.type == pygame.QUIT:
            save_game(show_msg=False)
            pygame.quit()
            sys.exit()
        elif ev.type == pygame.KEYDOWN and tab == "settings":
            if ev.key == pygame.K_RETURN:
                apply_supporter_code(code_input)
                code_input = ""
                code_active = False
            elif ev.key == pygame.K_BACKSPACE:
                code_input = code_input[:-1]
            else:
                if ev.unicode and ev.unicode.isprintable() and len(code_input) < 20:
                    code_input += ev.unicode
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            mx, my = screen_to_virtual(*ev.pos)
            kb_hit = False
            for kr, kt, kch in kb_keys:
                if kr.collidepoint(mx, my):
                    handle_kb_press(kt, kch, "code")
                    kb_hit = True
                    break
            if kb_hit:
                continue
            if code_rect and code_rect.collidepoint(mx, my):
                code_active = True
                continue
            hit_tab = False
            for k, r in t_rects.items():
                if r.collidepoint(mx, my):
                    tab = k
                    if k != "settings":
                        code_active = False
                    hit_tab = True
                    break
            if not hit_tab:
                for r, act, arg in acts:
                    if r.collidepoint(mx, my):
                        if act == "b1":
                            money -= items[arg]["buy"]
                            items[arg]["stock"] += 1
                            msg = f"+1 {items[arg]['name']} eklendi."
                        elif act == "b5":
                            q = min(5, max_cap - items[arg]["stock"])
                            money -= items[arg]["buy"] * q
                            queue_truck_order([(arg, q)])
                        elif act == "hire":
                            w = workers[arg]
                            money -= w["cost"]
                            w["n"] += 1
                            w["cost"] = round(w["cost"] * 1.55)
                            w["energy"] = 100.0
                            w["on_break"] = False
                            sync_workers()
                            msg = f"{w['name']} işe başladı!"
                        elif act == "promo":
                            w = workers[arg]
                            money -= w["promo_cost"]
                            w["lvl"] += 1
                            w["promo_cost"] = round(w["promo_cost"] * 1.60)
                            w["energy"] = 100.0
                            w["on_break"] = False
                            sync_workers()
                            msg = f"{w['name']} Sv.{w['lvl']} oldu!"
                        elif act == "break":
                            w = workers[arg]
                            if w["on_break"]:
                                w["on_break"] = False
                                w["energy"] = max(w["energy"], 75.0)
                                msg = f"{w['name']} dinlenip göreve döndü!"
                            else:
                                w["on_break"] = True
                                w["energy"] = min(100.0, w["energy"] + 40.0)
                                msg = f"{w['name']} mola verdi."
                        elif act == "shop_page":
                            shop_page = int(arg)
                        elif act == "cap":
                            money -= cap_cost
                            max_cap += 6
                            cap_cost = round(cap_cost * 1.5)
                            msg = f"Kapasite {max_cap} oldu!"
                        elif act == "prc":
                            money -= price_cost
                            mult = round(mult + 0.14, 2)
                            price_cost = round(price_cost * 1.55)
                            msg = "Piyasa fiyatları artırıldı!"
                        elif act == "light":
                            money -= light_cost
                            light_lvl += 1
                            light_cost = round(light_cost * 1.55)
                            msg = f"Aydınlatma Sv.{light_lvl} oldu!"
                        elif act == "cooler":
                            money -= cooler_cost
                            cooler_lvl += 1
                            cooler_cost = round(cooler_cost * 1.55)
                            msg = f"Soğutucu Sv.{cooler_lvl} oldu! Taze ürünler +%12 gelir."
                        elif act == "depot_cln":
                            dirts.clear()
                            clean = 100.0
                            if money >= depot_cost:
                                money -= depot_cost
                                depot_lvl += 1
                                max_cap += 4
                                depot_cost = round(depot_cost * 1.55)
                                msg = f"Ön temizlendi & Depo Sv.{depot_lvl} (+4 kapasite)!"
                            else:
                                msg = "Market önü temizlendi!"
                        elif act == "all":
                            order, cost_sum = [], 0
                            for idx, it in enumerate(items):
                                q = min(3, max_cap - it["stock"])
                                if q > 0:
                                    order.append((idx, q))
                                    cost_sum += q * it["buy"]
                            money -= cost_sum
                            queue_truck_order(order)
                        elif act == "gem_rest":
                            gems -= 1
                            for w in workers.values():
                                w["energy"] = 100.0
                                w["on_break"] = False
                            msg = "1 Elmas harcandı: Tüm işçiler dinç!"
                        elif act == "gem_boost":
                            gems -= 2
                            boost_timer = 30.0
                            msg = "2 Elmas harcandı: 30 sn +%35 gelir!"
                        elif act == "buy_branch":
                            b_name, b_tl, b_gem, b_inc = current_branch_cost()
                            money -= b_tl
                            gems -= b_gem
                            branches += 1
                            save_game(show_msg=False)
                            msg = f"{b_name} açıldı! Her 12 sn +TL {b_inc} bayi geliri!"
                        elif act == "upg_offline":
                            money -= offline_upg_tl
                            gems -= offline_upg_gem
                            offline_pct = min(85, offline_pct + 10)
                            offline_upg_tl = round(offline_upg_tl * 1.65)
                            offline_upg_gem = round(offline_upg_gem * 1.45)
                            save_game(show_msg=False)
                            msg = f"Çevrimdışı kazanç oranı %{offline_pct} oldu!"
                        elif act == "music_toggle":
                            music_on = not music_on
                            apply_music()
                            save_game(show_msg=False)
                            msg = "Müzik açıldı." if music_on else "Müzik kapatıldı."
                        elif act == "select_track":
                            selected_track = int(arg)
                            music_on = True
                            apply_music()
                            save_game(show_msg=False)
                            msg = f"Müzik: {TRACKS[selected_track][0]}"
                        elif act == "manual_save":
                            save_game(show_msg=True)
                        elif act == "redeem":
                            apply_supporter_code(code_input)
                            code_input = ""
                            code_active = False
                        elif act == "open_reset":
                            reset_modal = True
                            reset_input = ""
                            reset_err = ""
                            code_active = False
                        elif act == "adm_stock":
                            items[arg]["stock"] = min(max_cap, items[arg]["stock"] + 10)
                            msg = f"Admin: +10 {items[arg]['name']}"
                        elif act == "adm_rich":
                            money += 500000
                            gems += 50
                            msg = "Admin: +TL 500.000 ve +50 Elmas!"
                        elif act == "adm_full_stock":
                            for it in items:
                                it["stock"] = max_cap
                            msg = "Admin: Tüm stoklar dolduruldu!"
                        elif act == "adm_staff":
                            for w in workers.values():
                                w["n"] = w["max"]
                                w["lvl"] = max(w["lvl"], 3)
                                w["energy"] = 100.0
                                w["on_break"] = False
                            sync_workers()
                            msg = "Admin: Kadro ve seviyeler yükseltildi!"
                        break
    update(dt)
