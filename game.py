import os
import sys
import time
import random
import tkinter as tk
from PIL import Image, ImageTk
import pygame
import gif_pygame

from states import State, STATE_GIF, pick_state
from persistence import is_broken, set_broken, set_background

PANEL_W = 260


def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


ASSETS = resource_path("assets")
STATES_DIR = os.path.join(ASSETS, "states")

PET_CENTER_X = 0.5
PET_CENTER_Y = 0.5
PET_SCALE = 0.55

BG_FILES = {
    1: os.path.join(ASSETS, "backgrounds", "bg1.png"),
    2: os.path.join(ASSETS, "backgrounds", "bg2.png"),
}

ICON_CANDIDATES = [
    os.path.join(ASSETS, "icon.png"),
    os.path.join(ASSETS, "icon.jpg"),
]
DONT_LEAVE_CANDIDATES = [
    os.path.join(ASSETS, "dont_leave_me.png"),
    os.path.join(ASSETS, "icon.jpg"),
]


def _find_first(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return None


def _bg_size(bg_id):
    path = BG_FILES.get(bg_id, BG_FILES[1])
    try:
        img = Image.open(path)
        return img.size
    except Exception:
        return (480, 640)


def _format_age(seconds):
    seconds = int(seconds)
    if seconds < 60:
        return f"{seconds}s"
    minutes = seconds // 60
    if minutes < 60:
        s = seconds % 60
        return f"{minutes}m {s}s"
    hours = minutes // 60
    if hours < 24:
        m = minutes % 60
        return f"{hours}h {m}m"
    days = hours // 24
    if days < 365:
        h = hours % 24
        return f"{days}d {h}h"
    years = days // 365
    if years < 10:
        d = days % 365
        return f"{years}y {d}d"
    decades = years // 10
    y = years % 10
    return f"{decades} dec {y}y"


def load_anim(path, size=None):
    anim = gif_pygame.load(path)
    if anim is None:
        raise RuntimeError(f"Failed to load {path}")
    if size is not None:
        try:
            scaled = gif_pygame.transform.scale(anim, size)
            if scaled is not None:
                anim = scaled
        except Exception:
            pass
    return anim


def draw_anim(screen, anim, center, size):
    if anim is None:
        return
    target = anim
    if size is not None:
        try:
            scaled = gif_pygame.transform.scale(anim, size)
            if scaled is not None:
                target = scaled
        except Exception:
            target = anim
    if target is None:
        return
    try:
        w = target.get_width()
        h = target.get_height()
    except Exception:
        return
    pos = (center[0] - w // 2, center[1] - h // 2)
    if isinstance(target, pygame.Surface):
        screen.blit(target, pos)
    else:
        try:
            target.render(screen, pos)
        except Exception:
            pass


class Pet:
    DECAY = {
        "hunger": 0.08,
        "happiness": 0.06,
        "energy": 0.05,
        "hygiene": 0.04,
        "attention": 0.07,
    }

    def __init__(self):
        self.reset()

    def reset(self):
        self.hunger = 70.0
        self.happiness = 70.0
        self.energy = 70.0
        self.hygiene = 70.0
        self.health = 100.0
        self.attention = 70.0
        self.age = 0.0
        self.stage = "egg"
        self.stage_age = 0.0
        self.broken = is_broken()
        self.current_action = None
        self.action_timer = 0.0
        self.sleeping = False
        if self.broken:
            self.hunger = self.happiness = self.energy = 0.0
            self.hygiene = self.health = self.attention = 0.0

    def clamp(self):
        for k in ("hunger", "happiness", "energy", "hygiene", "health", "attention"):
            setattr(self, k, max(0.0, min(100.0, getattr(self, k))))

    def set_action(self, state, duration):
        self.current_action = state
        self.action_timer = duration

    def _can_act(self):
        return (not self.broken) and (not self.sleeping) and self.stage != "egg"

    def update(self, dt):
        if self.broken:
            return
        self.age += dt
        self.stage_age += dt
        if self.stage == "egg" and self.stage_age >= 20:
            self.stage, self.stage_age = "baby", 0
            self.set_action(State.HATCHING, 3.0)
        elif self.stage == "baby" and self.stage_age >= 120:
            self.stage, self.stage_age = "child", 0
            self.set_action(State.EVOLVED, 3.0)
        elif self.stage == "child" and self.stage_age >= 240:
            self.stage, self.stage_age = "adult", 0
            self.set_action(State.EVOLVED, 3.0)

        if self.stage != "egg":
            for stat, rate in self.DECAY.items():
                if stat == "energy" and self.sleeping:
                    continue
                setattr(self, stat, getattr(self, stat) - rate * dt)
            if self.sleeping:
                self.energy = min(100.0, self.energy + 4.0 * dt)
                self.health = min(100.0, self.health + 1.5 * dt)
            health_loss = 0.02
            if self.hunger < 20:
                health_loss += 0.10
            if self.hygiene < 20:
                health_loss += 0.05
            self.health -= health_loss * dt

        if self.action_timer > 0:
            self.action_timer -= dt
            if self.action_timer <= 0:
                self.current_action = None

        if (self.stage in ("child", "adult") and self.action_timer <= 0
                and not self.sleeping and random.random() < 0.01 * dt):
            self.set_action(State.SHOCKED, 2.0)

        if self.health <= 0:
            self.broken = True
            set_broken(True)
            self.hunger = self.happiness = self.energy = 0.0
            self.hygiene = self.health = self.attention = 0.0
        self.clamp()

    def feed(self):
        if not self._can_act():
            return
        if self.hunger >= 95:
            self.set_action(State.REFUSING, 2.0)
            return
        self.set_action(State.EATING, 2.5)
        self.hunger += 30
        self.energy += 5
        self.hygiene -= 5
        self.clamp()

    def snack(self):
        if not self._can_act():
            return
        self.set_action(State.SNACK, 2.0)
        self.hunger += 12
        self.happiness += 15
        self.health -= 5
        self.clamp()

    def play(self):
        if not self._can_act():
            return
        if self.energy < 15:
            self.set_action(State.TIRED, 2.0)
            return
        self.set_action(State.PLAYING, 2.5)
        self.happiness += 25
        self.energy -= 10
        self.attention += 15
        self.hygiene -= 8
        self.clamp()

    def wash(self):
        if not self._can_act():
            return
        self.set_action(State.BATHING, 3.0)
        self.hygiene += 50
        self.happiness += 5
        self.energy -= 5
        self.clamp()

    def toggle_sleep(self):
        if self.broken:
            return
        self.sleeping = not self.sleeping
        if not self.sleeping:
            self.current_action = None
            self.action_timer = 0.0

    def medicine(self):
        if not self._can_act():
            return
        self.set_action(State.MEDICINE, 3.0)
        self.health += 40
        self.happiness -= 5
        self.clamp()

    def scold(self):
        if not self._can_act():
            return
        self.set_action(State.SCOLDED, 2.0)
        self.happiness -= 20
        self.attention -= 10
        self.clamp()

    def cuddle(self):
        if not self._can_act():
            return
        self.set_action(State.LOVE, 2.0)
        self.happiness += 10
        self.attention += 20
        self.clamp()

    def pet_head(self):
        if self.broken:
            return
        self.set_action(State.LOVE, 2.0)
        self.attention += 20
        self.happiness += 10
        self.clamp()

    def upset_click(self):
        if self.broken:
            return
        self.set_action(State.ANGRY, 2.0)
        self.happiness -= 15
        self.attention -= 10
        self.health -= 5
        self.clamp()
        if self.health <= 0:
            self.broken = True
            set_broken(True)
            self.hunger = self.happiness = self.energy = 0.0
            self.hygiene = self.health = self.attention = 0.0


def _load_icon_surface(path):
    if not path:
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except Exception:
        return None


def _set_icons(root, icon_surface, icon_path):
    if icon_surface is not None:
        try:
            pygame.display.set_icon(icon_surface)
        except Exception:
            pass
    if icon_path:
        try:
            img = Image.open(icon_path).convert("RGBA")
            photo = ImageTk.PhotoImage(img)
            root.iconphoto(True, photo)
            root._icon_ref = photo
        except Exception:
            pass


def run_game(bg_choice):
    game_w, game_h = _bg_size(bg_choice)

    root = tk.Tk()
    root.title("SUPER-PYMAGOTCHI")
    root.configure(bg="#1e1e2e")
    root.resizable(True, True)
    root.minsize(PANEL_W, 420)

    use_embed = sys.platform != "darwin"

    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    max_w = int(sw * 0.92)
    max_h = int(sh * 0.85)

    init_w = PANEL_W + game_w if use_embed else PANEL_W
    init_w = min(init_w, max_w)
    init_h = min(game_h, max_h)

    root.geometry(f"{init_w}x{init_h}")

    pet = Pet()
    st = {
        "bg": bg_choice,
        "guilt_shown": False,
        "guilt_timer": 0.0,
        "running": True,
        "game_w": min(game_w, max_w - (PANEL_W if use_embed else 0)),
        "game_h": init_h,
        "screen": None,
    }

    panel = tk.Frame(root, bg="#1e1e2e", width=PANEL_W)
    panel.pack(side="left", fill="y")
    panel.pack_propagate(False)

    canvas_frame = None
    if use_embed:
        canvas_frame = tk.Frame(root, bg="black")
        canvas_frame.pack(side="right", fill="both", expand=True)
        canvas_frame.pack_propagate(False)

    tk.Label(panel, text="SUPER-PYMAGOTCHI", font=("Arial", 14, "bold"),
             fg="#ffd93d", bg="#1e1e2e").pack(pady=(10, 2))
    tk.Label(panel, text="Control Panel", font=("Arial", 9),
             fg="#aaaaaa", bg="#1e1e2e").pack(pady=(0, 6))

    stats_frame = tk.Frame(panel, bg="#1e1e2e")
    stats_frame.pack(fill="x", padx=10, pady=2)

    def make_stat_row(parent, label, color):
        row = tk.Frame(parent, bg="#1e1e2e")
        row.pack(fill="x", pady=2)
        tk.Label(row, text=label, fg="white", bg="#1e1e2e",
                 width=9, anchor="w", font=("Arial", 9, "bold")).pack(side="left")
        canvas = tk.Canvas(row, width=110, height=12, bg="#333333",
                           highlightthickness=0)
        canvas.pack(side="left", padx=3)
        bar = canvas.create_rectangle(0, 0, 0, 12, fill=color, outline="")
        val = tk.Label(row, text="0%", fg="white", bg="#1e1e2e",
                       width=4, anchor="w", font=("Arial", 9))
        val.pack(side="left")
        return {"canvas": canvas, "bar": bar, "label": val, "max_w": 110}

    stat_widgets = {
        "hunger":    make_stat_row(stats_frame, "Hunger",    "#ffb43c"),
        "energy":    make_stat_row(stats_frame, "Energy",    "#78c8ff"),
        "happiness": make_stat_row(stats_frame, "Happiness", "#ffdc3c"),
        "hygiene":   make_stat_row(stats_frame, "Hygiene",   "#64dcb4"),
        "attention": make_stat_row(stats_frame, "Attention", "#dc78ff"),
        "health":    make_stat_row(stats_frame, "Health",    "#ff6464"),
    }

    info_var = tk.StringVar(value="EGG | 0s")
    tk.Label(panel, textvariable=info_var, fg="#ffffff", bg="#1e1e2e",
             font=("Arial", 9, "bold")).pack(pady=4)

    tk.Frame(panel, bg="#3a3a5a", height=1).pack(fill="x", padx=10, pady=5)

    buttons_frame = tk.Frame(panel, bg="#1e1e2e")
    buttons_frame.pack(fill="x", padx=10)

    def make_btn(parent, text, command):
        return tk.Button(parent, text=text, command=command,
                         bg="white", fg="black", activebackground="#e0e0e0",
                         activeforeground="black", font=("Arial", 9, "bold"),
                         relief="raised", bd=2, pady=3)

    r1 = tk.Frame(buttons_frame, bg="#1e1e2e")
    r1.pack(fill="x", pady=2)
    make_btn(r1, "Feed",  pet.feed).pack(side="left", expand=True, fill="x", padx=1)
    make_btn(r1, "Snack", pet.snack).pack(side="left", expand=True, fill="x", padx=1)
    make_btn(r1, "Play",  pet.play).pack(side="left", expand=True, fill="x", padx=1)

    sleep_var = tk.StringVar(value="Sleep")

    def do_toggle_sleep():
        pet.toggle_sleep()
        sleep_var.set("Wake" if pet.sleeping else "Sleep")

    r2 = tk.Frame(buttons_frame, bg="#1e1e2e")
    r2.pack(fill="x", pady=2)
    make_btn(r2, "Wash",  pet.wash).pack(side="left", expand=True, fill="x", padx=1)
    tk.Button(r2, textvariable=sleep_var, command=do_toggle_sleep,
              bg="white", fg="black", activebackground="#e0e0e0",
              activeforeground="black", font=("Arial", 9, "bold"),
              relief="raised", bd=2, pady=3).pack(side="left", expand=True, fill="x", padx=1)
    make_btn(r2, "Med", pet.medicine).pack(side="left", expand=True, fill="x", padx=1)

    r3 = tk.Frame(buttons_frame, bg="#1e1e2e")
    r3.pack(fill="x", pady=2)
    make_btn(r3, "Scold", pet.scold).pack(side="left", expand=True, fill="x", padx=1)
    make_btn(r3, "Pet",   pet.cuddle).pack(side="left", expand=True, fill="x", padx=1)

    tk.Frame(panel, bg="#3a3a5a", height=1).pack(fill="x", padx=10, pady=5)

    bg_frame = tk.Frame(panel, bg="#1e1e2e")
    bg_frame.pack(fill="x", padx=10)
    tk.Label(bg_frame, text="Background:", fg="white", bg="#1e1e2e",
             font=("Arial", 9, "bold")).pack(anchor="w")

    bg_var = tk.IntVar(value=bg_choice)

    def on_bg_change():
        new = bg_var.get()
        st["bg"] = new
        set_background(new)
        load_bg()

    tk.Radiobutton(bg_frame, text="Living Room", variable=bg_var, value=1,
                   command=on_bg_change, bg="#1e1e2e", fg="white",
                   selectcolor="#3a3a5a", activebackground="#1e1e2e",
                   activeforeground="white", font=("Arial", 9)).pack(anchor="w")
    tk.Radiobutton(bg_frame, text="Bedroom", variable=bg_var, value=2,
                   command=on_bg_change, bg="#1e1e2e", fg="white",
                   selectcolor="#3a3a5a", activebackground="#1e1e2e",
                   activeforeground="white", font=("Arial", 9)).pack(anchor="w")

    def revive():
        set_broken(False)
        pet.reset()

    revive_btn = tk.Button(panel, text="Start a New Pet", command=revive,
                           bg="white", fg="black", activebackground="#e0e0e0",
                           activeforeground="black", font=("Arial", 10, "bold"),
                           pady=4)

    quit_btn = tk.Button(panel, text="Quit", command=lambda: on_close(),
                         bg="white", fg="black", activebackground="#e0e0e0",
                         activeforeground="black", font=("Arial", 9, "bold"),
                         pady=3)
    quit_btn.pack(side="bottom", fill="x", padx=10, pady=6)

    root.update()

    if use_embed:
        os.environ["SDL_WINDOWID"] = str(canvas_frame.winfo_id())
    else:
        os.environ.pop("SDL_WINDOWID", None)

    pygame.font.init()
    pygame.display.init()
    st["screen"] = pygame.display.set_mode((st["game_w"], st["game_h"]), pygame.RESIZABLE)
    pygame.display.set_caption("SUPER-PYMAGOTCHI")
    pygame.event.pump()

    normal_icon_path = _find_first(ICON_CANDIDATES)
    dont_leave_path = _find_first(DONT_LEAVE_CANDIDATES)

    normal_icon_surf = _load_icon_surface(normal_icon_path)
    dont_leave_icon_surf = _load_icon_surface(dont_leave_path)

    _set_icons(root, normal_icon_surf, normal_icon_path)

    raw_bg = None

    def _load_raw_bg():
        nonlocal raw_bg
        path = BG_FILES.get(st["bg"], BG_FILES[1])
        raw_bg = None
        if os.path.exists(path):
            try:
                raw_bg = pygame.image.load(path).convert()
            except Exception:
                raw_bg = None

    bg_surface = [pygame.Surface((st["game_w"], st["game_h"]))]
    bg_rect = [bg_surface[0].get_rect()]

    def _render_bg():
        w, h = st["game_w"], st["game_h"]
        surf = pygame.Surface((w, h))
        surf.fill((40, 40, 60))
        if raw_bg is not None:
            rw, rh = raw_bg.get_width(), raw_bg.get_height()
            scale = min(w / rw, h / rh)
            nw, nh = max(1, int(rw * scale)), max(1, int(rh * scale))
            try:
                scaled = pygame.transform.smoothscale(raw_bg, (nw, nh))
                surf.blit(scaled, ((w - nw) // 2, (h - nh) // 2))
            except Exception:
                pass
        bg_surface[0] = surf
        bg_rect[0] = surf.get_rect(topleft=(0, 0))

    def load_bg():
        _load_raw_bg()
        _render_bg()

    load_bg()

    anim_cache = {}

    def get_anim(s):
        if s not in anim_cache:
            p = os.path.join(STATES_DIR, STATE_GIF[s] + ".gif")
            try:
                anim_cache[s] = load_anim(p)
            except Exception:
                surf = pygame.Surface((200, 200), pygame.SRCALPHA)
                surf.fill((255, 220, 60, 200))
                anim_cache[s] = surf
        return anim_cache[s]

    font_big_cache = {}
    font_small_cache = {}

    def get_fonts():
        size_big = max(14, int(st["game_h"] * 0.035))
        size_small = max(10, int(st["game_h"] * 0.022))
        if size_big not in font_big_cache:
            font_big_cache[size_big] = pygame.font.SysFont("Arial", size_big, bold=True)
        if size_small not in font_small_cache:
            font_small_cache[size_small] = pygame.font.SysFont("Arial", size_small, bold=True)
        return font_big_cache[size_big], font_small_cache[size_small]

    def pet_center(w, h):
        return int(w * PET_CENTER_X), int(h * PET_CENTER_Y)

    def pet_size_of(w, h):
        return max(1, int(w * PET_SCALE)), max(1, int(h * PET_SCALE))

    def head_zone(w, h):
        cx, cy = pet_center(w, h)
        pw, ph = pet_size_of(w, h)
        head_w = int(pw * 0.7)
        head_h = int(ph * 0.45)
        return pygame.Rect(cx - head_w // 2, cy - ph // 2, head_w, head_h)

    def pet_zone(w, h):
        cx, cy = pet_center(w, h)
        pw, ph = pet_size_of(w, h)
        return pygame.Rect(cx - pw // 2, cy - ph // 2, pw, ph)

    current_state = [None]
    current_anim = [None]
    last_broken = [pet.broken]

    pointer = {
        "down": False,
        "start_pos": None,
        "last_pos": None,
        "moved": 0.0,
        "swiped": False,
        "last_swipe_time": 0.0,
    }

    def apply_icons(surf, path):
        _set_icons(root, surf, path)

    def on_close():
        if pet.broken:
            do_quit()
            return
        if st["guilt_shown"]:
            set_broken(True)
            do_quit()
            return
        st["guilt_shown"] = True
        st["guilt_timer"] = 5.0
        apply_icons(dont_leave_icon_surf, dont_leave_path)

    def do_quit():
        st["running"] = False
        try:
            pygame.quit()
        except Exception:
            pass
        try:
            root.destroy()
        except Exception:
            pass

    root.protocol("WM_DELETE_WINDOW", on_close)

    def on_resize(event=None):
        if event is not None and use_embed:
            try:
                nw = max(200, canvas_frame.winfo_width())
                nh = max(200, canvas_frame.winfo_height())
                if nw != st["game_w"] or nh != st["game_h"]:
                    st["game_w"] = nw
                    st["game_h"] = nh
                    st["screen"] = pygame.display.set_mode((nw, nh), pygame.RESIZABLE)
                    _render_bg()
            except Exception:
                pass

    if use_embed:
        canvas_frame.bind("<Configure>", on_resize)

    def update_buttons():
        if pet.broken != last_broken[0]:
            if pet.broken:
                revive_btn.pack(fill="x", padx=10, pady=4, before=quit_btn)
            else:
                revive_btn.pack_forget()
            last_broken[0] = pet.broken

    def process_pointer_down(x, y):
        pointer["down"] = True
        pointer["start_pos"] = (x, y)
        pointer["last_pos"] = (x, y)
        pointer["moved"] = 0.0
        pointer["swiped"] = False

    def process_pointer_move(x, y):
        if not pointer["down"]:
            return
        lx, ly = pointer["last_pos"]
        dx = x - lx
        dy = y - ly
        dist = (dx * dx + dy * dy) ** 0.5
        if dist > 0:
            pointer["moved"] += dist
        pointer["last_pos"] = (x, y)
        w, h = st["game_w"], st["game_h"]
        if pointer["moved"] > 40 and pet_zone(w, h).collidepoint(x, y):
            now = time.time()
            if now - pointer["last_swipe_time"] > 0.25:
                pointer["last_swipe_time"] = now
                pointer["swiped"] = True
                pet.pet_head()

    def process_pointer_up(x, y):
        if not pointer["down"]:
            return
        was_swipe = pointer["swiped"]
        pointer["down"] = False
        if was_swipe:
            return
        w, h = st["game_w"], st["game_h"]
        if head_zone(w, h).collidepoint(x, y):
            pet.pet_head()
        else:
            pet.upset_click()

    def handle_events():
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                on_close()
            elif ev.type == pygame.VIDEORESIZE:
                st["game_w"] = max(200, ev.w)
                st["game_h"] = max(200, ev.h)
                st["screen"] = pygame.display.set_mode(
                    (st["game_w"], st["game_h"]), pygame.RESIZABLE)
                _render_bg()
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                process_pointer_down(*ev.pos)
            elif ev.type == pygame.MOUSEMOTION:
                process_pointer_move(*ev.pos)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                process_pointer_up(*ev.pos)
            elif ev.type == pygame.FINGERDOWN:
                w, h = st["game_w"], st["game_h"]
                x = int(ev.x * w)
                y = int(ev.y * h)
                process_pointer_down(x, y)
            elif ev.type == pygame.FINGERMOTION:
                w, h = st["game_w"], st["game_h"]
                x = int(ev.x * w)
                y = int(ev.y * h)
                process_pointer_move(x, y)
            elif ev.type == pygame.FINGERUP:
                w, h = st["game_w"], st["game_h"]
                x = int(ev.x * w)
                y = int(ev.y * h)
                process_pointer_up(x, y)

    last_tick = [time.time()]

    def game_loop():
        if not st["running"]:
            return
        now = time.time()
        dt = now - last_tick[0]
        last_tick[0] = now
        if dt > 0.5:
            dt = 0.5

        handle_events()

        if st["guilt_shown"] and st["guilt_timer"] > 0:
            st["guilt_timer"] -= dt
            if st["guilt_timer"] <= 0:
                st["guilt_shown"] = False
                apply_icons(normal_icon_surf, normal_icon_path)

        pet.update(dt)

        cur = pick_state(pet)
        if cur != current_state[0]:
            current_state[0] = cur
            anim = get_anim(cur)
            if anim is not None and not isinstance(anim, pygame.Surface):
                try:
                    anim.reset()
                except Exception:
                    pass
            current_anim[0] = anim

        scr = st["screen"]
        if scr is None:
            root.after(16, game_loop)
            return
        w, h = st["game_w"], st["game_h"]

        scr.fill((0, 0, 0))
        scr.blit(bg_surface[0], bg_rect[0])

        if current_anim[0] is not None:
            draw_anim(scr, current_anim[0], pet_center(w, h), pet_size_of(w, h))

        font_big, font_small = get_fonts()

        if pet.broken:
            msg = font_big.render("YOUR PET IS GONE", True, (255, 80, 80))
            scr.blit(msg, msg.get_rect(center=(w // 2, int(h * 0.05))))

        pygame.display.flip()

        for key, widget in stat_widgets.items():
            val = getattr(pet, key)
            widget["canvas"].coords(widget["bar"], 0, 0,
                                    int(widget["max_w"] * val / 100), 12)
            widget["label"].config(text=f"{int(val)}%")

        info = f"{pet.stage.upper()} | {_format_age(pet.age)}"
        if pet.sleeping:
            info += " | Zzz"
        info_var.set(info)

        update_buttons()

        root.after(16, game_loop)

    game_loop()
    root.mainloop()