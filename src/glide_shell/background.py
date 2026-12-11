# SPDX-License-Identifier: MPL-2.0
"""Shell-Paket 29: bounded background work with delivery on the Tk thread (Shell 0.11.0).

Long file, conversion or computation work runs in worker threads; results
come back to the Tk thread through the owner widget's `AfterScope` (polling
a thread-safe queue), so widgets are only touched on the Tk thread and never
after their owner is destroyed. Jobs have a priority, can be cancelled, and a
newer job with the same `key` makes older results stale (they are dropped,
not delivered). The queue is bounded; `submit` refuses work when full.

Public interface:

- `TaskQueue(owner, workers=2, max_pending=64, poll_ms=30)`:
  `submit(fn, *args, on_done=None, on_error=None, priority=0, key=None)` →
  `Job` or None when full/closed; `cancel(job)`; `cancel_key(key)`;
  `pending()`; `close(wait=False, *, timeout=5.0)` (also on owner destroy);
  `shutdown_event`; `stats()`.
- `Job` with `id`, `key`, `priority`, `cancelled`, `state`
  (``queued``/``running``/``done``/``failed``/``cancelled``/``stale``).

`fn` must not touch Tk. `on_done(result)` and `on_error(exc)` run on the Tk
thread. Pass Tk-independent inputs and return Tk-independent results.
Workers may observe `shutdown_event` for cooperative cancellation. Exceptions
without `on_error` are counted in `stats()["errors"]`.
"""
from __future__ import annotations

from collections import deque
import heapq
import itertools
import math
import threading
import time
import traceback

from glide_shell import window_lifetime


class Job:
    __slots__ = ("id", "key", "priority", "fn", "args", "on_done", "on_error", "cancelled", "state", "generation")

    def __init__(self, job_id, fn, args, on_done, on_error, priority, key, generation):
        self.id, self.fn, self.args = job_id, fn, args
        self.on_done, self.on_error = on_done, on_error
        self.priority, self.key, self.generation = priority, key, generation
        self.cancelled = False
        self.state = "queued"

    def _release_callbacks(self):
        self.on_done = self.on_error = None


def _invoke(fn, args):
    try:
        return True, fn(*args)
    except BaseException as error:  # noqa: BLE001 – delivered on the Tk thread
        # Keep the error and stack locations. Strip the invocation wrapper
        # and clear locals from completed frames, including chained failures.
        pending = [error]
        seen = set()
        error.__traceback__ = error.__traceback__.tb_next
        while pending:
            current = pending.pop()
            if current is None or id(current) in seen:
                continue
            seen.add(id(current))
            traceback.clear_frames(current.__traceback__)
            pending.extend((current.__cause__, current.__context__))
            if isinstance(current, BaseExceptionGroup):
                pending.extend(current.exceptions)
        return False, error


class TaskQueue:
    def __init__(self, owner, workers=2, max_pending=64, poll_ms=30):
        self.owner = owner
        self.max_pending = int(max_pending)
        self.poll_ms = int(poll_ms)
        self.scope = window_lifetime.scope_for(owner)
        self._heap = []
        self._lock = threading.Condition()
        self._results = deque()
        self._jobs = {}
        self._tk_thread = threading.current_thread()
        self._shutdown_event = threading.Event()
        self._ids = itertools.count(1)
        self._generations = {}
        self._closed = False
        self._poll = None
        self.counts = {"submitted": 0, "done": 0, "errors": 0, "cancelled": 0, "stale": 0, "refused": 0}
        self._threads = [threading.Thread(target=self._work, name=f"glide-shell-task-{i}", daemon=True)
                         for i in range(max(1, int(workers)))]
        owner.bind("<Destroy>", self._destroyed, add="+")
        for thread in self._threads:
            thread.start()

    @property
    def shutdown_event(self):
        """Event workers may read or wait on. Only the queue sets it."""
        return self._shutdown_event

    def _check_tk_thread(self):
        if threading.current_thread() is not self._tk_thread:
            raise RuntimeError("TaskQueue must be submitted to and closed on its Tk thread")

    # --- Tk-Seite ---------------------------------------------------------------
    def submit(self, fn, *args, on_done=None, on_error=None, priority=0, key=None):
        with self._lock:
            if self._closed or len(self._heap) >= self.max_pending:
                self.counts["refused"] += 1
                return None
            self._check_tk_thread()
            generation = None
            if key is not None:
                generation = self._generations.get(key, 0) + 1
                self._generations[key] = generation
            job = Job(next(self._ids), fn, args, on_done, on_error, priority, key, generation)
            heapq.heappush(self._heap, (-priority, job.id, job))
            self._jobs[job.id] = job
            self.counts["submitted"] += 1
            self._lock.notify()
        self._ensure_poll()
        return job

    def cancel(self, job):
        with self._lock:
            if job is not None and job.state in ("queued", "running"):
                job.cancelled = True
                return True
            return False

    def cancel_key(self, key):
        with self._lock:
            self._generations[key] = self._generations.get(key, 0) + 1
            jobs = [job for _priority, _id, job in self._heap if job.key == key]
            for job in jobs:
                job.cancelled = True
            return len(jobs)

    def pending(self):
        with self._lock:
            return sum(1 for _p, _i, j in self._heap if not j.cancelled)

    def stats(self):
        with self._lock:
            return {**self.counts, "pending": self.pending(), "workers": len(self._threads), "closed": self._closed}

    def _ensure_poll(self):
        if self._poll is None and not self._closed and not self.scope.closed:
            self._poll = self.scope.after(self.poll_ms, self._deliver)

    def _deliver(self):
        self._poll = None
        try:
            while not self._closed:
                with self._lock:
                    if not self._results:
                        return
                    job, ok, value = self._results.popleft()
                    del self._jobs[job.id]
                    if job.cancelled:
                        job.state = "cancelled"
                        self.counts["cancelled"] += 1
                        callback = None
                    elif job.key is not None and self._generations.get(job.key) != job.generation:
                        job.state = "stale"
                        self.counts["stale"] += 1
                        callback = None
                    elif ok:
                        job.state = "done"
                        self.counts["done"] += 1
                        callback = job.on_done
                    else:
                        job.state = "failed"
                        self.counts["errors"] += 1
                        callback = job.on_error
                job._release_callbacks()
                if callable(callback) and not self._closed:
                    callback(value)
        finally:
            if self._jobs:
                self._ensure_poll()

    def close(self, wait=False, *, timeout=5.0):
        """Close on the Tk thread. Return whether all workers have exited.

        With wait=True, use one timeout budget (seconds) for all workers.
        False reports outstanding workers and permits a later wait. An owner
        destroy closes without waiting. Running functions must cooperate to
        terminate early, and no queued or undelivered job gets a callback.
        """
        self._check_tk_thread()
        if wait and (not math.isfinite(timeout) or timeout < 0):
            raise ValueError("timeout must be finite and non-negative")
        deadline = time.monotonic() + timeout if wait else None
        with self._lock:
            if not self._closed:
                self._closed = True
                jobs, self._jobs = self._jobs, {}
                results, self._results = self._results, deque()
                self._heap.clear()
                generations, self._generations = self._generations, {}
                for job in jobs.values():
                    job.cancelled = True
                    job.state = "cancelled"
                self.counts["cancelled"] += len(jobs)
                self._shutdown_event.set()
                self._lock.notify_all()
            else:
                jobs = None
        if jobs is not None:
            scope, self.scope = self.scope, None
            self.owner = None
            poll, self._poll = self._poll, None
            if poll is not None:
                scope.cancel(poll)
            # Drop callbacks, arguments and buffered results on the Tk thread,
            # outside the worker lock.
            for job in jobs.values():
                job._release_callbacks()
                job.fn, job.args = None, ()
            del jobs, results, generations
        if wait:
            for thread in self._threads:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                thread.join(min(remaining, threading.TIMEOUT_MAX))
        return not any(thread.is_alive() for thread in self._threads)

    def _destroyed(self, event):
        if event.widget is self.owner:
            self.close()

    # --- Arbeiter ---------------------------------------------------------------
    def _work(self):
        while True:
            with self._lock:
                while not self._heap and not self._closed:
                    self._lock.wait()
                if self._closed:
                    return
                _priority, _id, job = heapq.heappop(self._heap)
                fn, args = job.fn, job.args
                job.fn, job.args = None, ()
                should_run = not job.cancelled
                if should_run:
                    job.state = "running"
            ok, value = _invoke(fn, args) if should_run else (True, None)
            with self._lock:
                if not self._closed:
                    self._results.append((job, ok, value))
            del fn, args, job, value
