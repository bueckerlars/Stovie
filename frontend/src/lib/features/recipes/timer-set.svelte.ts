export type RunningTimer = {
  id: number;
  label: string;
  /** Epoch ms when the timer ends (robust against throttled background tabs). */
  endsAt: number;
  seconds: number;
  done: boolean;
  /** Stopwatch: counts up from `endsAt - seconds` and never rings. */
  stopwatch?: boolean;
  pausedAt?: number;
  /** Finished and not yet acknowledged: shows the popout. */
  alert?: boolean;
};

const RING_LIMIT = 30_000;

/** Several kitchen timers at once. A finished one notifies and rings until stopped, 30 s at most. */
export class TimerSet {
  timers = $state<RunningTimer[]>([]);
  now = $state(Date.now());
  #next = 1;
  #interval: ReturnType<typeof setInterval> | undefined;
  #audio: AudioContext | undefined;
  #alarm: ReturnType<typeof setInterval> | undefined;
  #ringUntil = 0;

  /** Call from a tap so the audio context may start (autoplay rules). */
  start(label: string, seconds: number): number {
    this.#unlockAudio();
    this.#askToNotify();
    const id = this.#next++;
    this.timers.push({
      id,
      label,
      seconds,
      endsAt: Date.now() + seconds * 1000,
      done: false
    });
    this.#run();
    return id;
  }

  startStopwatch(): number {
    const now = Date.now();
    const id = this.#next++;
    this.now = now;
    this.timers.push({
      id,
      label: 'Stoppuhr',
      seconds: 0,
      endsAt: now,
      done: false,
      stopwatch: true
    });
    this.#run();
    return id;
  }

  elapsed(timer: RunningTimer): number {
    return Math.max(0, Math.floor(((timer.pausedAt ?? this.now) - timer.endsAt) / 1000));
  }

  /** Pauses or resumes a stopwatch. */
  toggle(id: number) {
    const timer = this.timers.find((t) => t.id === id);
    if (!timer?.stopwatch) return;
    const now = Date.now();
    if (timer.pausedAt === undefined) timer.pausedAt = now;
    else {
      timer.endsAt += now - timer.pausedAt;
      timer.pausedAt = undefined;
      this.#run();
    }
    this.tick(now);
  }

  remove(id: number) {
    this.timers = this.timers.filter((t) => t.id !== id);
    this.#quietIfIdle();
  }

  /** Adds or takes time from a timer; a finished one starts again with the added time. */
  adjust(id: number, delta: number) {
    const timer = this.timers.find((t) => t.id === id);
    if (!timer || timer.stopwatch || (timer.done && delta <= 0)) return;
    const now = Date.now();
    timer.endsAt = (timer.done ? now : timer.endsAt) + delta * 1000;
    timer.seconds = timer.done ? delta : timer.seconds + delta;
    timer.done = false;
    timer.alert = false;
    this.#quietIfIdle();
    this.#run();
    this.tick(now);
  }

  /** Stops the ringing; finished timers stay until removed. */
  silence() {
    for (const timer of this.timers) timer.alert = false;
    this.#quietIfIdle();
  }

  remaining(timer: RunningTimer): number {
    return timer.done ? 0 : Math.max(0, (timer.endsAt - this.now) / 1000);
  }

  /** Elapsed share of a countdown, 0 to 1. */
  progress(timer: RunningTimer): number {
    return Math.min(1, Math.max(0, 1 - this.remaining(timer) / timer.seconds));
  }

  stop() {
    clearInterval(this.#interval);
    this.#interval = undefined;
    this.#quiet();
    void this.#audio?.close();
  }

  #run() {
    if (this.#interval) return;
    this.#interval = setInterval(() => this.tick(), 250);
  }

  tick(at = Date.now()) {
    this.now = at;
    for (const timer of this.timers) {
      if (!timer.done && !timer.stopwatch && at >= timer.endsAt) {
        timer.done = true;
        timer.alert = true;
        void this.#notify(timer);
        this.#startAlarm();
      }
    }
    if (this.timers.every((t) => t.done || t.pausedAt !== undefined)) {
      clearInterval(this.#interval);
      this.#interval = undefined;
    }
  }

  #unlockAudio() {
    try {
      this.#audio ??= new AudioContext();
      void this.#audio.resume();
    } catch {
      // No Web Audio: the visible alert and vibration still work.
    }
  }

  #askToNotify() {
    if (globalThis.Notification?.permission === 'default') void Notification.requestPermission();
  }

  async #notify(timer: RunningTimer) {
    // In the foreground the popout is enough.
    if (!document.hidden && document.hasFocus()) return;
    if (globalThis.Notification?.permission !== 'granted') return;
    const options = { body: timer.label, tag: `timer-${timer.id}` };
    try {
      // Android only allows notifications through the service worker.
      const worker = await navigator.serviceWorker?.getRegistration();
      if (worker) await worker.showNotification('Timer abgelaufen', options);
      else new Notification('Timer abgelaufen', options);
    } catch {
      // The popout and sound still work.
    }
  }

  #startAlarm() {
    this.#ringUntil = Date.now() + RING_LIMIT;
    if (this.#alarm) return;
    this.#ring();
    this.#alarm = setInterval(() => {
      if (Date.now() >= this.#ringUntil) this.#quiet();
      else this.#ring();
    }, 1500);
  }

  #quietIfIdle() {
    if (!this.timers.some((t) => t.alert)) this.#quiet();
  }

  #quiet() {
    clearInterval(this.#alarm);
    this.#alarm = undefined;
    navigator.vibrate?.(0);
  }

  #ring() {
    navigator.vibrate?.([300, 150, 300, 150, 300]);
    const audio = this.#audio;
    if (!audio) return;
    for (let i = 0; i < 3; i++) {
      const osc = audio.createOscillator();
      const gain = audio.createGain();
      osc.frequency.value = 880;
      gain.gain.value = 0.2;
      osc.connect(gain).connect(audio.destination);
      const at = audio.currentTime + i * 0.4;
      osc.start(at);
      osc.stop(at + 0.2);
    }
  }
}
