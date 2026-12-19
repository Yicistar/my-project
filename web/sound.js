"use strict";

/**
 * 古风拟音：全部用 WebAudio 现场合成，不依赖任何音频文件。
 * 首次用户手势后解锁 AudioContext；静音状态存 localStorage。
 */
const Sound = (() => {
  let ctx = null;
  let master = null;
  let enabled = localStorage.getItem("tcmgame_sound") !== "off";

  function ensure() {
    if (ctx) return ctx;
    const Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return null;
    ctx = new Ctor();
    master = ctx.createGain();
    master.gain.value = 0.32;
    master.connect(ctx.destination);
    return ctx;
  }

  function unlock() {
    const audio = ensure();
    if (audio && audio.state === "suspended") audio.resume();
  }

  function tone({ freq = 440, type = "sine", dur = 0.2, gain = 0.15, slideTo = null, delay = 0 }) {
    if (!enabled) return;
    const audio = ensure();
    if (!audio) return;
    const t0 = audio.currentTime + delay;
    const osc = audio.createOscillator();
    const envelope = audio.createGain();
    osc.type = type;
    osc.frequency.setValueAtTime(freq, t0);
    if (slideTo) osc.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur);
    envelope.gain.setValueAtTime(0.0001, t0);
    envelope.gain.exponentialRampToValueAtTime(gain, t0 + 0.012);
    envelope.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    osc.connect(envelope);
    envelope.connect(master);
    osc.start(t0);
    osc.stop(t0 + dur + 0.03);
  }

  function noiseBurst({ dur = 0.2, gain = 0.2, cutoff = 600, delay = 0 }) {
    if (!enabled) return;
    const audio = ensure();
    if (!audio) return;
    const t0 = audio.currentTime + delay;
    const length = Math.max(1, Math.floor(audio.sampleRate * dur));
    const buffer = audio.createBuffer(1, length, audio.sampleRate);
    const data = buffer.getChannelData(0);
    for (let i = 0; i < length; i += 1) data[i] = Math.random() * 2 - 1;
    const source = audio.createBufferSource();
    source.buffer = buffer;
    const filter = audio.createBiquadFilter();
    filter.type = "lowpass";
    filter.frequency.value = cutoff;
    const envelope = audio.createGain();
    envelope.gain.setValueAtTime(gain, t0);
    envelope.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
    source.connect(filter);
    filter.connect(envelope);
    envelope.connect(master);
    source.start(t0);
    source.stop(t0 + dur);
  }

  const patches = {
    // 拨弦
    play() {
      tone({ freq: 392, type: "triangle", dur: 0.24, gain: 0.16 });
      tone({ freq: 588, type: "sine", dur: 0.18, gain: 0.06, delay: 0.02 });
    },
    // 编钟 / 木鱼
    heal() {
      tone({ freq: 660, type: "sine", dur: 0.22, gain: 0.1 });
      tone({ freq: 990, type: "sine", dur: 0.34, gain: 0.06, delay: 0.06 });
    },
    // 闷鼓
    damage() {
      noiseBurst({ dur: 0.22, gain: 0.26, cutoff: 420 });
      tone({ freq: 90, type: "sine", dur: 0.26, gain: 0.18, slideTo: 54 });
    },
    // 低音嗡鸣
    toxin() {
      tone({ freq: 110, type: "sawtooth", dur: 0.5, gain: 0.12, slideTo: 82 });
      tone({ freq: 116, type: "sawtooth", dur: 0.5, gain: 0.07 });
    },
    syndrome() {
      tone({ freq: 132, type: "sine", dur: 0.36, gain: 0.12, slideTo: 96 });
    },
    fuse() {
      tone({ freq: 330, type: "triangle", dur: 0.18, gain: 0.14 });
      tone({ freq: 494, type: "triangle", dur: 0.24, gain: 0.12, delay: 0.13 });
    },
    select() {
      tone({ freq: 720, type: "triangle", dur: 0.05, gain: 0.05 });
    },
    win() {
      [523, 659, 784, 1047].forEach((freq, index) => {
        tone({ freq, type: "sine", dur: 0.5, gain: 0.1, delay: index * 0.12 });
      });
    },
    lose() {
      [330, 262, 196].forEach((freq, index) => {
        tone({ freq, type: "triangle", dur: 0.45, gain: 0.12, delay: index * 0.16 });
      });
    },
  };

  function play(name) {
    if (!enabled) return;
    unlock();
    const patch = patches[name];
    if (patch) patch();
  }

  function setEnabled(value) {
    enabled = value;
    localStorage.setItem("tcmgame_sound", value ? "on" : "off");
    if (value) {
      unlock();
      play("select");
    }
  }

  return { play, setEnabled, isEnabled: () => enabled, unlock };
})();
