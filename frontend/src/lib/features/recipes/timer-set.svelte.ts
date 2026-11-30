export type RunningTimer = {
  id: number;
  label: string;
  /** Epoch ms when the timer ends (robust against throttled background tabs). */
  endsAt: number;
  seconds: number;
  done: boolean;
};

/** Several kitchen timers at once. Rings (sound + vibration) when one ends. */
export class TimerSet {
  timers = $state<RunningTimer[]>([]);
  now = $state(Date.now());
  #next = 1;
  #interval: ReturnType<typeof setInterval> | undefined;
  #audio: AudioContext | undefined;

  /** Call from a tap so the audio context may start (autoplay rules). */
  start(label: string, seconds: number) {
    this.#unlockAudio();
    this.timers.push({
      id: this.#next++,
      label,
      seconds,
      endsAt: Date.now() + seconds * 1000,
      done: false
    });
    this.#run();
  }

  remove(id: number) {
    this.timers = this.timers.filter((t) => t.id !== id);
  }

  remaining(timer: RunningTimer): number {
    return timer.done ? 0 : Math.max(0, (timer.endsAt - this.now) / 1000);
  }

  stop() {
    clearInterval(this.#interval);
    this.#interval = undefined;
    void this.#audio?.close();
  }

  #run() {
    if (this.#interval) return;
    this.#interval = setInterval(() => this.tick(), 250);
  }

  tick(at = Date.now()) {
    this.now = at;
    for (const timer of this.timers) {
      if (!timer.done && at >= timer.endsAt) {
        timer.done = true;
        this.#ring();
      }
    }
    if (this.timers.every((t) => t.done)) {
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
