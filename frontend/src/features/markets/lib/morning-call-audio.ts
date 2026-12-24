"use client";

/**
 * Viabiliza+Markets Morning Call Original — Signature Broadcast Theme Engine.
 *
 * Original, royalty-free Web Audio API synthesizer evoking an authoritative,
 * hypnotic pan-African financial newsroom countdown:
 *  - Deep sub-bass heartbeat pulse (92 BPM)
 *  - Warm minor-9th brass/pad bed (D minor -> Bbmaj7 -> Gm9 -> A7sus4)
 *  - Subtle rhythmic clockwork arpeggio (keeps anticipation high before 08:00 WAT)
 *  - Iconic 3-note newsroom opening sting / chime when transitioning LIVE
 *
 * Also supports an optional custom studio MP3/WAV override via `themeUrl`
 * (e.g. NEXT_PUBLIC_MORNING_CALL_THEME_URL) with the same smooth fade-out.
 */

export interface MorningCallAudioController {
  start: (volume?: number) => Promise<void>;
  stop: () => void;
  fadeOutToLiveSting: (fadeSeconds?: number) => void;
  setVolume: (volume: number) => void;
  isPlaying: () => boolean;
  dispose: () => void;
}

const BPM = 92;
const BEAT_SEC = 60 / BPM; // ~0.652s
const BAR_SEC = BEAT_SEC * 4;

// Chord frequencies (Hz): Dm9 -> Bbmaj7 -> Gm9 -> A7sus4
const CHORD_PROGRESSION: number[][] = [
  [73.42, 146.83, 220.0, 261.63, 329.63], // D2, D3, A3, C4, E4
  [58.27, 116.54, 220.0, 233.08, 293.66], // Bb1, Bb2, A3, Bb3, D4
  [98.0, 196.0, 233.08, 293.66, 349.23],  // G2, G3, Bb3, D4, F4
  [55.0, 110.0, 220.0, 293.66, 329.63],   // A1, A2, A3, D4, E4
];

// Hypnotic subtle clockwork motif (D minor pentatonic / 9th)
const ARP_PATTERN = [293.66, 440.0, 349.23, 523.25, 293.66, 440.0, 329.63, 440.0];

export function createMorningCallThemeEngine(customThemeUrl?: string | null): MorningCallAudioController {
  let ctx: AudioContext | null = null;
  let masterGain: GainNode | null = null;
  let loopTimer: ReturnType<typeof setTimeout> | null = null;
  let audioEl: HTMLAudioElement | null = null;
  let playing = false;
  let currentVolume = 0.65;
  let barIndex = 0;

  function ensureContext(): AudioContext | null {
    if (typeof window === "undefined") return null;
    if (!ctx) {
      const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!Ctor) return null;
      ctx = new Ctor();
      masterGain = ctx.createGain();
      masterGain.gain.value = currentVolume;
      masterGain.connect(ctx.destination);
    }
    return ctx;
  }

  function schedulePulse(ac: AudioContext, dest: AudioNode, time: number, freq: number, strength: number) {
    const osc = ac.createOscillator();
    const g = ac.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, time);
    osc.frequency.exponentialRampToValueAtTime(Math.max(36, freq * 0.55), time + 0.22);
    g.gain.setValueAtTime(0.0001, time);
    g.gain.linearRampToValueAtTime(strength, time + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, time + 0.34);
    osc.connect(g);
    g.connect(dest);
    osc.start(time);
    osc.stop(time + 0.36);
  }

  function schedulePadChord(ac: AudioContext, dest: AudioNode, startTime: number, freqs: number[]) {
    const filter = ac.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.setValueAtTime(520, startTime);
    filter.frequency.linearRampToValueAtTime(980, startTime + BAR_SEC * 0.65);
    filter.frequency.linearRampToValueAtTime(460, startTime + BAR_SEC);
    filter.Q.value = 1.4;
    filter.connect(dest);

    freqs.forEach((f, idx) => {
      const osc = ac.createOscillator();
      const g = ac.createGain();
      osc.type = idx === 0 ? "triangle" : "sawtooth";
      osc.frequency.setValueAtTime(f, startTime);
      osc.detune.setValueAtTime(idx % 2 === 0 ? -4 : 4, startTime);

      const peak = idx === 0 ? 0.16 : 0.032;
      g.gain.setValueAtTime(0.0001, startTime);
      g.gain.linearRampToValueAtTime(peak, startTime + 0.45);
      g.gain.setValueAtTime(peak * 0.85, startTime + BAR_SEC - 0.5);
      g.gain.exponentialRampToValueAtTime(0.0001, startTime + BAR_SEC + 0.15);

      osc.connect(g);
      g.connect(filter);
      osc.start(startTime);
      osc.stop(startTime + BAR_SEC + 0.2);
    });
  }

  function scheduleArpTick(ac: AudioContext, dest: AudioNode, time: number, freq: number, accent: boolean) {
    const osc = ac.createOscillator();
    const filter = ac.createBiquadFilter();
    const g = ac.createGain();

    osc.type = "triangle";
    osc.frequency.setValueAtTime(freq, time);
    filter.type = "bandpass";
    filter.frequency.value = freq * 2;
    filter.Q.value = 1.8;

    const peak = accent ? 0.095 : 0.05;
    g.gain.setValueAtTime(0.0001, time);
    g.gain.linearRampToValueAtTime(peak, time + 0.008);
    g.gain.exponentialRampToValueAtTime(0.0001, time + 0.26);

    osc.connect(filter);
    filter.connect(g);
    g.connect(dest);
    osc.start(time);
    osc.stop(time + 0.28);
  }

  function scheduleBar() {
    if (!playing || !ctx || !masterGain) return;
    const now = ctx.currentTime + 0.04;
    const chord = CHORD_PROGRESSION[barIndex % CHORD_PROGRESSION.length];

    // Warm newsroom pad
    schedulePadChord(ctx, masterGain, now, chord);

    // Deep broadcast heartbeat pulse on beats 1, 2.5, 3, 4
    schedulePulse(ctx, masterGain, now, chord[0], 0.34);
    schedulePulse(ctx, masterGain, now + BEAT_SEC * 1.5, chord[0] * 1.0, 0.18);
    schedulePulse(ctx, masterGain, now + BEAT_SEC * 2.0, chord[0], 0.26);
    schedulePulse(ctx, masterGain, now + BEAT_SEC * 3.0, chord[0] * 1.0, 0.22);

    // Clockwork eighth-note motif
    for (let step = 0; step < 8; step++) {
      const t = now + step * (BEAT_SEC / 2);
      const note = ARP_PATTERN[step % ARP_PATTERN.length];
      scheduleArpTick(ctx, masterGain, t, note, step === 0 || step === 4);
    }

    barIndex += 1;
    loopTimer = setTimeout(scheduleBar, BAR_SEC * 1000 - 40);
  }

  function playOpeningSting(ac: AudioContext) {
    // Iconic 3-note newsroom opening chime (D4 -> A4 -> D5) + low impact hit
    const stingGain = ac.createGain();
    stingGain.gain.value = Math.min(1, currentVolume * 1.15);
    stingGain.connect(ac.destination);

    const t0 = ac.currentTime + 0.05;
    schedulePulse(ac, stingGain, t0, 73.42, 0.45);
    const notes: Array<[number, number, number]> = [
      [0.0, 293.66, 0.24],
      [0.2, 440.0, 0.24],
      [0.42, 587.33, 0.32],
    ];
    notes.forEach(([offset, freq, vol]) => {
      const osc = ac.createOscillator();
      const over = ac.createOscillator();
      const g = ac.createGain();
      osc.type = "triangle";
      over.type = "sine";
      osc.frequency.setValueAtTime(freq, t0 + offset);
      over.frequency.setValueAtTime(freq * 2, t0 + offset);
      g.gain.setValueAtTime(0.0001, t0 + offset);
      g.gain.linearRampToValueAtTime(vol, t0 + offset + 0.015);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + offset + 1.4);
      osc.connect(g);
      over.connect(g);
      g.connect(stingGain);
      osc.start(t0 + offset);
      over.start(t0 + offset);
      osc.stop(t0 + offset + 1.45);
      over.stop(t0 + offset + 1.45);
    });
  }

  function clearLoop() {
    if (loopTimer) {
      clearTimeout(loopTimer);
      loopTimer = null;
    }
  }

  return {
    async start(volume?: number) {
      if (typeof volume === "number") {
        currentVolume = Math.max(0, Math.min(1, volume));
      }
      if (playing) return;

      const cleanUrl = (customThemeUrl || "").trim();
      if (cleanUrl && typeof window !== "undefined") {
        try {
          audioEl = new Audio(cleanUrl);
          audioEl.loop = true;
          audioEl.volume = currentVolume;
          await audioEl.play();
          playing = true;
          return;
        } catch {
          // Fall back cleanly to built-in original synthesizer
          audioEl = null;
        }
      }

      const ac = ensureContext();
      if (!ac || !masterGain) return;
      if (ac.state === "suspended") {
        await ac.resume();
      }
      masterGain.gain.cancelScheduledValues(ac.currentTime);
      masterGain.gain.setValueAtTime(0.0001, ac.currentTime);
      masterGain.gain.linearRampToValueAtTime(currentVolume, ac.currentTime + 1.1);
      playing = true;
      barIndex = 0;
      scheduleBar();
    },

    stop() {
      playing = false;
      clearLoop();
      if (audioEl) {
        audioEl.pause();
        audioEl.currentTime = 0;
        audioEl = null;
      }
      if (ctx && masterGain) {
        masterGain.gain.cancelScheduledValues(ctx.currentTime);
        masterGain.gain.setValueAtTime(0.0001, ctx.currentTime);
      }
    },

    fadeOutToLiveSting(fadeSeconds = 2.4) {
      const ac = ensureContext();
      if (playing) {
        playing = false;
        clearLoop();
        if (audioEl) {
          const el = audioEl;
          const startVol = el.volume;
          const steps = 20;
          const stepMs = (fadeSeconds * 1000) / steps;
          let i = 0;
          const fadeInt = setInterval(() => {
            i += 1;
            el.volume = Math.max(0, startVol * (1 - i / steps));
            if (i >= steps) {
              clearInterval(fadeInt);
              el.pause();
              el.currentTime = 0;
              audioEl = null;
            }
          }, stepMs);
        }
        if (ctx && masterGain) {
          const now = ctx.currentTime;
          masterGain.gain.cancelScheduledValues(now);
          masterGain.gain.setValueAtTime(Math.max(0.0001, masterGain.gain.value), now);
          masterGain.gain.exponentialRampToValueAtTime(0.0001, now + fadeSeconds);
        }
      }
      if (ac) {
        if (ac.state === "suspended") {
          void ac.resume().then(() => playOpeningSting(ac));
        } else {
          playOpeningSting(ac);
        }
      }
    },

    setVolume(volume: number) {
      currentVolume = Math.max(0, Math.min(1, volume));
      if (audioEl) {
        audioEl.volume = currentVolume;
      }
      if (ctx && masterGain && playing) {
        masterGain.gain.setTargetAtTime(currentVolume, ctx.currentTime, 0.08);
      }
    },

    isPlaying() {
      return playing;
    },

    dispose() {
      this.stop();
      if (ctx) {
        void ctx.close();
        ctx = null;
        masterGain = null;
      }
    },
  };
}
