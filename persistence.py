import os
from dotenv import load_dotenv, set_key

ENV_PATH = os.path.join(os.path.expanduser("~"), ".pymagotchi.env")


def init_env():
    if not os.path.exists(ENV_PATH):
        with open(ENV_PATH, "w") as f:
            f.write("BROKEN=False\n")
            f.write("BACKGROUND=1\n")
    load_dotenv(ENV_PATH, override=True)
    if os.getenv("BROKEN") is None:
        set_key(ENV_PATH, "BROKEN", "False")
    if os.getenv("BACKGROUND") is None:
        set_key(ENV_PATH, "BACKGROUND", "1")
    load_dotenv(ENV_PATH, override=True)


def is_broken() -> bool:
    return os.getenv("BROKEN") == "True"


def set_broken(value: bool):
    set_key(ENV_PATH, "BROKEN", "True" if value else "False")
    load_dotenv(ENV_PATH, override=True)


def get_background() -> int:
    try:
        return int(os.getenv("BACKGROUND", "1"))
    except ValueError:
        return 1


def set_background(n: int):
    set_key(ENV_PATH, "BACKGROUND", str(n))
    load_dotenv(ENV_PATH, override=True)