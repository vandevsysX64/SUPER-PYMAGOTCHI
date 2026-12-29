import os
import sys
import tkinter as tk
from PIL import Image, ImageTk

from persistence import get_background, set_background, is_broken, set_broken


def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


ASSETS = resource_path("assets")
BG_FILES = {
    1: os.path.join(ASSETS, "backgrounds", "bg1.png"),
    2: os.path.join(ASSETS, "backgrounds", "bg2.png"),
}


def choose_background():
    root = tk.Tk()
    root.title("SUPER-PYMAGOTCHI - Choose Your Background")
    root.configure(bg="#1e1e2e")
    root.geometry("720x540")
    root.resizable(False, False)

    result = {"choice": None, "revived": False}

    tk.Label(root, text="SUPER-PYMAGOTCHI", font=("Arial", 28, "bold"),
             fg="#ffd93d", bg="#1e1e2e").pack(pady=(18, 4))
    tk.Label(root, text="Choose a background for your pet",
             font=("Arial", 12), fg="#dddddd", bg="#1e1e2e").pack(pady=(0, 16))

    preview = tk.Frame(root, bg="#1e1e2e")
    preview.pack(pady=8)

    images = {}
    for i, path in BG_FILES.items():
        try:
            img = Image.open(path)
            img.thumbnail((300, 300))
            images[i] = ImageTk.PhotoImage(img)
        except Exception as e:
            print(f"Could not load {path}: {e}")
            images[i] = None

    selected = {"value": get_background()}
    if selected["value"] not in BG_FILES:
        selected["value"] = 1

    buttons = {}

    def select(n):
        selected["value"] = n
        for i, b in buttons.items():
            b.configure(relief="sunken" if i == n else "raised",
                        bd=4 if i == n else 2)

    for i in BG_FILES:
        frame = tk.Frame(preview, bg="#1e1e2e", padx=8)
        frame.pack(side="left")
        if images[i]:
            tk.Label(frame, image=images[i], bg="#1e1e2e").pack()
        else:
            tk.Label(frame, text=f"bg{i} missing", width=30, height=15,
                     bg="#333", fg="white").pack()
        btn = tk.Button(frame, text=f"Background {i}", font=("Arial", 11, "bold"),
                        bg="white", fg="black", activebackground="#e0e0e0",
                        activeforeground="black",
                        command=lambda n=i: select(n))
        btn.pack(pady=6)
        buttons[i] = btn

    select(selected["value"])

    if is_broken():
        tk.Label(root, text="Your pet is gone forever.",
                 font=("Arial", 12, "bold"), fg="#ff6666", bg="#1e1e2e").pack(pady=(8, 0))

        def revive():
            set_broken(False)
            result["revived"] = True
            result["choice"] = selected["value"]
            set_background(selected["value"])
            root.destroy()

        tk.Button(root, text="Start a New Pet", font=("Arial", 12, "bold"),
                  bg="white", fg="black", activebackground="#e0e0e0",
                  activeforeground="black", padx=20, pady=6,
                  command=revive).pack(pady=(6, 0))

    def start():
        set_background(selected["value"])
        result["choice"] = selected["value"]
        root.destroy()

    tk.Button(root, text="START", font=("Arial", 16, "bold"),
              bg="white", fg="black", activebackground="#e0e0e0",
              activeforeground="black", padx=50, pady=10,
              command=start).pack(pady=16)

    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
    return result["choice"]