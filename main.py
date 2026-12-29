import sys
from persistence import init_env
from start_screen import choose_background
from game import run_game


def main():
    init_env()
    choice = choose_background()
    if choice is None:
        print("No background chosen - exiting.")
        sys.exit(0)
    run_game(choice)


main()