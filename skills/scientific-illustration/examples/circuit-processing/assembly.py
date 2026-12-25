"""Circuit assembly in steps: joining a thin-film pad to a lead with copper tape and a clip."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from steps import *  # noqa: E402,F403

def pad(s, x):
    s.box(x - 20, x + 20, -20, 40, 12, 15, FILM)   # pad
    s.box(x - 7, x + 7, -90, -20, 12, 15, FILM)    # trace


def tape(s, x, z=15):
    s.box(x - 14, x + 14, 0, 62, z, z + 5, TAPE)


def step(title, xs=(0,), tape_on=False, clips=()):
    s = Step(title)
    half = 95 if len(xs) > 1 else 62
    for x in xs if clips else ():   # lower jaw first: the sheet hides what is under it
        s.prism(x, 50, 96, -9, -2, 5, 9, STEEL)
    s.box(-half, half, -100, 60, 0, 12, BASE)
    for x in xs:
        pad(s, x)
    for x in xs if tape_on else ():
        tape(s, x)
    for x, colour in zip(xs, clips):
        s.prism(x, 40, 96, 21, 27, 5, 9, STEEL)
        s.prism(x, 94, 134, 2, 22, 9, 13, colour)
    return s


one = step("1. Bare pad")
one.label((-45, 30, 12), "PI film", ABOVE, -10)
one.label((0, 10, 15), "Cu film", ABOVE, 30)
two = step("2. Lay the copper tape")
tape(two, 0, 62)   # the tape, held above the pad it goes on
two.label((0, 30, 67), "Copper tape", ABOVE)
three = step("3. Clip on the tape", tape_on=True, clips=(RED,))
three.label((0, 118, 2), "Alligator clip", BELOW)
four = step("4. One clip per pad", xs=(-58, 0, 58), tape_on=True, clips=(RED, BLACK, BLUE))
STEPS = [one, two, three, four]


def drop_arrow(steps, centres, dy):
    """The tape coming down on its pad, inside step 2."""
    two = steps[1]
    x0 = centres[1] - (min(two.xs) + max(two.xs)) / 2
    a, b = two.at((0, 31, 56)), two.at((0, 31, 22))
    return [f'<path d="M{x0 + a[0]:.1f} {AXIS + a[1]:.1f} L{x0 + b[0]:.1f} {AXIS + b[1]:.1f}" stroke="#000000" stroke-width="1.6" marker-end="url(#a)"/>']


render([STEPS], "assembly", extra=drop_arrow)
