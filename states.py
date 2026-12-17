from enum import Enum


class State(str, Enum):
    EGG        = "egg_wobbling"
    HATCHING   = "hatching"
    HAPPY_IDLE = "happy_idle"
    HUNGRY     = "hungry"
    EATING     = "eating"
    SNACK      = "snack_treat"
    REFUSING   = "refusing_no"
    BATHING    = "bathing_washing"
    DIRTY      = "dirty"
    PLAYING    = "playing_laughing"
    LOVE       = "excited_love"
    BORED      = "sad_bored"
    CRYING     = "crying_attention"
    ANGRY      = "angry_tantrum"
    SCOLDED    = "scolded_guilty"
    SICK       = "sick"
    MEDICINE   = "taking_medicine"
    SLEEPING   = "sleeping"
    TIRED      = "tired_sleepy"
    SHOCKED    = "shocked_scared"
    EVOLVED    = "evolved_celebration"
    DEAD       = "dead_ghost"


STATE_GIF = {s: s.value for s in State}


def pick_state(pet) -> State:
    if pet.broken:
        return State.DEAD
    if pet.current_action is not None and pet.action_timer > 0:
        return pet.current_action
    if pet.stage == "egg":
        return State.EGG
    if pet.sleeping:
        return State.SLEEPING
    if pet.health < 25:
        return State.SICK
    if pet.hunger < 20:
        return State.HUNGRY
    if pet.hygiene < 20:
        return State.DIRTY
    if pet.energy < 20:
        return State.TIRED
    if pet.attention < 20:
        return State.CRYING
    if pet.happiness < 25:
        return State.BORED
    return State.HAPPY_IDLE