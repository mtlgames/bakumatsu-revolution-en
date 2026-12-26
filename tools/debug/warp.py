"""Debug tool: boot the game cold and drive it to any scene (PPSSPPHeadless debugger API, no Lua).

Library for tools/debug/scenes.py. `Game` plays button routes and runs Python hooks at EBOOT addresses
(breakpoints), which is how a warp changes what the game is about to do. Addresses are EBOOT virtual addresses;
docs/re/debug.md says how each was found.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(ROOT, "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import psp  # noqa: E402

ADHOC_INI = os.path.join(ROOT, "tools", "debug", "adhoc.ini")
LOAD = 0x08804000  # where the PSP loads the module: runtime address = LOAD + EBOOT vaddr
ISO = os.path.join(ROOT, "rom", "Bakumatsu Revolution.iso")


# Routes (psp.py format: "FRAMES KEYS;..."), each starting where the previous one ends.
def tap(key, gap=20, hold=6):
    return f"{hold} {key};{gap} -"


def routes(*parts):
    return ";".join(parts)


# cold boot -> the title's はじめから / つづきから
TITLE_PROMPT = routes("300 -", tap("circle", 300), tap("circle", 1200))  # two notices, then the logos
TITLE_MENU = routes(TITLE_PROMPT, tap("start", 200))
CREATE = routes(TITLE_MENU, tap("circle", 250, 10))  # hero creation
OSK = routes(CREATE, tap("circle", 150))
NAMED = routes(OSK, tap("circle"), tap("circle"), tap("circle", 60), tap("start", 150))
CONFIRM = routes(NAMED, tap("down"), tap("down"), tap("down"), tap("circle", 90), tap("circle", 300),
                 "8 circle;150 -")
# confirm "はい": the opening event (station 0) starts
NEW_GAME = routes(CONFIRM, "8 left;20 -", "8 circle;400 -")
# press through the opening event, back out of the warehouse tutorial menu to the town's main menu
TOWN = routes(NEW_GAME, *[tap("circle", 40, 8)] * 45, "200 -", tap("cross", 100, 8), tap("cross", 100, 8))


class Game:
    def __init__(self, out, iso=ISO, state=None, memstick=None, net=False):
        """memstick: a folder to start from (that of the run which made the state); default none, a new console.
        net: wireless on, with an ad hoc server on this machine only."""
        import shutil

        shutil.rmtree(os.path.join(out, "memstick"), ignore_errors=True)
        if memstick:
            shutil.copytree(memstick, os.path.join(out, "memstick"))
        self.out, self.iso = out, iso
        self.extra = [f"--appendconfig={ADHOC_INI}"] if net else []
        self._start(state)

    def _start(self, state=None):
        self.run = psp.Run(psp.find_emu(None), self.iso, self.out, state=state, extra=self.extra)
        self.ws = self.run.ws
        self.hooks = {}
        self.at = 0  # frame reached
        self._hit = None

    def reboot(self):
        """Restart the console, keeping the memory stick (what the game saved in this run)."""
        self.run.close()
        self._start()

    # ---- memory and registers ----
    def read(self, vaddr, size):
        return self.ws.mem(LOAD + vaddr, size)

    def write(self, vaddr, data):
        import base64

        self.ws.call("memory.write", address=LOAD + vaddr, base64=base64.b64encode(data).decode())

    def word(self, vaddr):
        return int.from_bytes(self.read(vaddr, 4), "little")

    def reg(self, name):
        return self.ws.call("cpu.getReg", name=name)["uintValue"]

    def set_reg(self, name, value):
        self.ws.call("cpu.setReg", name=name, value=value)

    def hook(self, vaddr, fn):
        """Call fn(game, vaddr) each time the game is about to execute vaddr."""
        self.ws.call("cpu.breakpoint.add", address=LOAD + vaddr)
        self.hooks[vaddr] = fn

    def unhook(self, vaddr):
        self.ws.call("cpu.breakpoint.remove", address=LOAD + vaddr)
        del self.hooks[vaddr]

    # ---- time and input ----
    def frame(self):
        return self.run.frame()

    def run_to(self, frame):
        """Run to a frame, in steps: psp.py gives up on a stop after 30 s, which a long wait takes on a busy machine."""
        for step in range(int(self.at) + 240, int(frame), 240):
            self._run_to(step)
        self._run_to(frame)

    def _run_to(self, frame):
        target = self.run.base + round(frame * psp.FRAME_US)
        while True:
            st = self.ws.call("cpu.status")
            if st["stepping"]:
                fn = self.hooks.get(st["pc"] - LOAD)
                if fn and (st["us"], st["pc"]) != self._hit:  # the clock has whole microseconds: two hooks can share one
                    self._hit = st["us"], st["pc"]
                    fn(self, st["pc"] - LOAD)
                if st["us"] >= target - 100:
                    break
                self.ws.events = [e for e in self.ws.events if e.get("event") != "cpu.stepping"]
                self.ws.call("cpu.runUntilTime", us=target)
            elif st["us"] >= target - 100:
                break
            self.run.wait_stop(target)
        self.at = frame

    def wait(self, frames):
        self.run.press(set())
        self.run_to(self.at + frames)

    def press(self, keys, frames):
        self.run.press(set(keys))
        self.run_to(self.at + frames)

    def play(self, route):
        """Play "FRAMES KEYS;..." (psp.py route format)."""
        for n, keys in psp.parse_route(route):
            self.press(keys, n)
        self.run.press(set())

    def shot(self, name):
        return self.run.shot(name)

    def save_state(self, path):
        self.run.save_state(path)

    def close(self):
        self.run.close()
