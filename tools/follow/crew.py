"""Lines worked out at the same time, by as many processes as the machine has cores to spare (used by shares.py: gentle()).

What becomes of a line goes with the lines beside it and with its trunk, so the lines are gone through one after the
other. Crew.go() comes to exactly what that comes to, but begins a line as soon as nothing it looks at is still being
worked out. What a process finds out about a line it keeps, and the line always goes to the same process."""
import os
import traceback
import multiprocessing as mp
from multiprocessing.connection import wait

JOBS = int(os.environ.get('FOLLOW_JOBS', 0)) or max((os.cpu_count() or 2) - 1, 1)


class Crew:
    def __init__(self, work, jobs=JOBS):
        """work(kept, key, *what): works out the line `key`; kept: a dictionary that stays from one time to the next. The
        processes start as copies of this one: what `work` uses has to be there by now, and what changes has to come
        with `what`."""
        self.work, self.kept, self.pipes, self.home, self.load = work, {}, [], {}, [0.0] * jobs
        if jobs > 1:
            fork = mp.get_context('fork')
            for _ in range(jobs):
                here, there = fork.Pipe()
                self.pipes.append(here)
                fork.Process(target=self._serve, args=(there,), daemon=True).start()
                there.close()

    def _serve(self, pipe):
        for p in self.pipes:                                          # (the other ends: so that this process sees it when the first one is gone)
            p.close()
        while True:
            try:
                what = pipe.recv()
            except EOFError:
                return
            try:
                pipe.send((what[0], True, self.work(self.kept, *what)))
            except Exception:                                         # (told to the first process, which stops with it)
                pipe.send((what[0], False, traceback.format_exc()))

    def close(self):
        for p in self.pipes:
            p.close()
        self.pipes = []

    def share_out(self, weights):
        """Gives every line that has no process yet the one with the least to do. weights: line -> how much work it is."""
        for key in sorted(weights, key=lambda k: -weights[k]):
            if key not in self.home:
                self.home[key] = min(range(len(self.load)), key=self.load.__getitem__)
                self.load[self.home[key]] += weights[key]

    def go(self, tasks):
        """Goes through the tasks as if one after the other. A task: (the line, the other lines it looks at, ask, take). ask()
        gives what the line is worked out with (None: there is nothing to do), take() gets what came out."""
        if not self.pipes:
            for key, _, ask, take in tasks:
                what = ask()
                if what is not None:
                    take(self.work(self.kept, key, *what))
            return
        left, busy = list(tasks), {}                                  # (busy: process -> the line it works on, and what gets the result)
        while left or busy:
            # one is begun if no task before it still changes what it looks at, nor still has to look at what it changes. (And
            # if its process has nothing to do: with a second task on its way to one that is sending, both would wait)
            ahead, seen, later = {key for key, _ in busy.values()}, set(), []
            for key, looks, ask, take in left:
                p = self.home.get(key)                                # (none: a line with one bone all along, its ask() does all there is)
                if p in busy or key in ahead or key in seen or ahead & looks:
                    ahead.add(key)
                    seen |= looks
                    later.append((key, looks, ask, take))
                    continue
                what = ask()
                if what is not None:
                    self.pipes[p].send((key, *what))
                    busy[p] = key, take
                    ahead.add(key)
            left = later
            for pipe in wait([self.pipes[p] for p in busy]) if busy else ():
                key, good, found = pipe.recv()
                if not good:
                    raise RuntimeError(f'line {key}: {found}')
                busy.pop(self.home[key])[1](found)
