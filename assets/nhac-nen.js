/* Âm vang vũ trụ. Share only the sound controls, leaving the book's reader in charge of its text and timing. */
(() => {
  'use strict';
  const $ = s => document.querySelector(s);
  const home = $('.ttw-sound');
  const button = $('.ttw-music');
  if (!button) return;
  const tr = (vi, en) => document.documentElement.lang === 'en' ? en : vi;
  const Context = window.AudioContext || window.webkitAudioContext;
  const status = home ? $('.ttw-message') : $('#msg');
  const message = text => {
    if (status) { status.textContent = text; status.hidden = !text && !!home; }
  };
  // A chapter names its own piece and loop length (tools/tao_nhac.py). Other pages share Cosmic Echoes.
  const piece = button.dataset.nhac, loopLength = +button.dataset.vong;
  const memory = 'ttw-music-position-v1' + (piece || '');
  const saveMusic = t => {
    try {
      if (t == null) sessionStorage.removeItem(memory);
      else sessionStorage.setItem(memory, String(t));
    } catch {}
  };
  function lastMusic() {
    try { return parseFloat(sessionStorage.getItem(memory)); } catch { return NaN; }
  }
  // Turning music off lasts for this visit. A new visit opens with music again.
  const optOut = 'ttw-music-off';
  const isOff = () => { try { return sessionStorage.getItem(optOut) === '1'; } catch { return false; } };
  const setOff = off => {
    try { off ? sessionStorage.setItem(optOut,'1') : sessionStorage.removeItem(optOut); } catch {}
  };
  let armed = false, armTimer;
  let currentVoice = () => null;
  let ctx, track, clip, preparing = false, attempt = 0, pending, fadeEnd = 0;
  let refreshHome = () => {};
  function paint() {
    const on = !!track || preparing;
    button.setAttribute('aria-pressed', String(on));
    button.querySelector('span').textContent = preparing ? tr('Đang tải…','Loading…')
      : on ? tr('Tắt nhạc','Stop music') : tr('Bật nhạc','Play music');
    button.title = piece ? tr('Nhạc của chương này','Music for this chapter') : tr('Âm vang vũ trụ','Cosmic Echoes');
    refreshHome();
  }

  // The overlapping low notes coincide at this offset in the 48 kHz master.
  // Only the rendered copy is blended. The original MP3 is left intact.
  function blend(buffer) {
    const rate = buffer.sampleRate;
    const period = Math.round(rate * 2489524 / 48000);
    const a = Math.round(rate * 1.7), b = Math.round(rate * 4.65);
    const start = Math.round(rate * 5.25);
    if (buffer.length <= start + period) throw Error('Incomplete soundtrack');
    for (let c = 0; c < buffer.numberOfChannels; c++) {
      const pcm = buffer.getChannelData(c);
      for (let j = a; j < b; j++) {
        const mix = (1 - Math.cos(Math.PI * (j-a)/(b-a-1))) / 2;
        pcm[period+j] = ((1-mix)*pcm[period+j] + mix*pcm[j]) / Math.sqrt(1-.65*mix*(1-mix));
      }
      pcm.set(pcm.subarray(b, start+1), period+b);
    }
    return {buffer, first:start/rate, end:(start+period)/rate};
  }
  let loading;
  function loadTrack() {
    return loading ??= fetchTrack().catch(e => { loading = null; throw e; });
  }
  async function fetchTrack() {
    const response = await fetch(piece || '/assets/am-vang-vu-tru.mp3');
    if (!response.ok) throw Error('Soundtrack unavailable');
    const buffer = await ctx.decodeAudioData(await response.arrayBuffer());
    if (!piece) return blend(buffer);
    return {buffer, first:.5, end:Math.min(.5 + loopLength, buffer.duration)};
  }
  function musicPosition() {
    const t = track.offset + Math.max(0, ctx.currentTime - track.start);
    return t < clip.end ? t : clip.first + (t-clip.first) % (clip.end-clip.first);
  }
  function stopMusic(seconds=0, preserve=false) {
    ++attempt;
    preparing = false;
    if (!preserve) saveMusic(null);
    if (track) {
      const {node, gain} = track;
      const now = ctx.currentTime, level = gain.value;
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(level, now);
      gain.linearRampToValueAtTime(0, now+seconds);
      node.stop(now+seconds);
      fadeEnd = performance.now() + seconds*1000;
      track = null;
    }
    paint();
  }
  function cancel() {
    if (!pending) return false;
    clearTimeout(pending.timer);
    pending.reject(new DOMException('Cancelled','AbortError'));
    pending = null;
    message('');
    paint();
    return true;
  }
  function openContext() {
    if (ctx) return;
    ctx = new Context();
    ctx.addEventListener('statechange', () => {
      if (ctx.state === 'running') { if (armed) begin(); }
      else if (track) {
        saveMusic(musicPosition());
        stopMusic(0,true);
        armed = !isOff();
      }
    });
  }
  // Play as the page opens. Where the browser forbids sound before a gesture (iPhone, and
  // usually a first visit elsewhere), stay armed and start on the first tap, click or key.
  function autoStart() {
    if (!Context || isOff() || track || preparing || currentVoice()?.paused === false) return;
    armed = true;
    try { openContext(); } catch { armed = false; return; }
    loadTrack().catch(()=>{});
    if (ctx.state === 'running') begin();
    else ctx.resume().catch(()=>{});
  }
  // The short wait lets a tap on Listen, or on a sentence, claim the sound first.
  function begin() {
    clearTimeout(armTimer);
    armTimer = setTimeout(() => {
      if (!armed || document.hidden || pending || currentVoice()?.paused === false) return;
      startMusic(lastMusic(), true);
    }, 350);
  }
  function disarm() { armed = false; clearTimeout(armTimer); }
  function firstGesture(event) {
    if (!armed || track || preparing || event.target.closest?.('.ttw-music')) return;
    if (ctx.state === 'running') begin();
    else ctx.resume().catch(()=>{});
  }
  for (const type of ['pointerup','touchend','click','keydown']) {
    addEventListener(type, firstGesture, {capture:true, passive:true});
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden && armed) autoStart(); });
  async function startMusic(offset=0, automatic=false) {
    if (!Context || track || preparing) return;
    cancel();
    const id = ++attempt;
    try {
      openContext();
      // Never leave a blocked autoplay in "loading".
      if (automatic && ctx.state !== 'running') return;
      preparing = true;
      message('');
      paint();
      if (ctx.state !== 'running') await ctx.resume();
      if (id !== attempt) return;
      if (!clip) clip = await loadTrack();
      if (id !== attempt) return;
      if (ctx.state !== 'running' || (automatic && currentVoice()?.paused === false)) return;
      currentVoice()?.pause();
      const node = ctx.createBufferSource(), volume = ctx.createGain();
      const start = ctx.currentTime;
      node.buffer = clip.buffer;
      node.loopStart = clip.first; node.loopEnd = clip.end; node.loop = true;
      node.connect(volume); volume.connect(ctx.destination);
      const gain = volume.gain;
      gain.setValueAtTime(0,start);
      gain.linearRampToValueAtTime(1,start+.38);
      node.onended = () => { node.disconnect(); volume.disconnect(); };
      offset = Number.isFinite(offset) && offset > 0 && offset < clip.end ? offset : 0;
      node.start(start,offset);
      track = {node,gain,start,offset};
      disarm();
      saveMusic(offset);
    } catch {
      if (id === attempt) {
        saveMusic(null);
        disarm();
        message(tr('Chưa phát được nhạc. Chạm để thử lại.','Could not play music. Tap to retry.'));
      }
    } finally {
      if (id === attempt) { preparing = false; paint(); }
    }
  }
  function narrate(audio) {
    disarm();
    cancel();
    message('');
    const wasPlaying = !!track;
    stopMusic(1.2);
    const wait = (fadeEnd ? fadeEnd - performance.now() : 0) + 120;
    if (!wasPlaying && wait <= 120) return audio.play();
    // Activate the same media element inside the tap on iOS. Pause it synchronously,
    // before it emits a sample, then play from that position after the fade.
    audio.play().catch(()=>{});
    audio.pause();
    return new Promise((resolve,reject) => {
      const timer = setTimeout(() => {
        pending = null;
        message('');
        if (currentVoice() !== audio) { reject(new DOMException('Voice changed','AbortError')); paint(); return; }
        audio.play().then(resolve,reject);
        paint();
      }, Math.max(0,wait));
      pending = {timer,reject};
      message(tr('Nhạc đang nhỏ dần…','Fading out music…'));
      paint();
    });
  }
  window.ttwMusic = {
    connect(getVoice) { currentVoice = getVoice; },
    narrate, cancel, waiting:()=>!!pending
  };
  button.addEventListener('click', () => {
    if (track || preparing) { disarm(); setOff(true); stopMusic(.38); message(''); }
    else { disarm(); setOff(false); startMusic(lastMusic()); }
  });
  button.hidden = !Context;
  new MutationObserver(paint).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});

  if (home) {
    const listen = $('.ttw-listen'), transport = $('.ttw-transport'), seek = $('.ttw-seek');
    const back = $('.ttw-rewind'), forward = $('.ttw-forward');
    const time = $('.ttw-time'), total = $('.ttw-duration');
    const format = n => Math.floor(n/60)+':'+String(Math.floor(n%60)).padStart(2,'0');
    const language = () => tr('vi','en');
    const isEnglish = () => language()==='en';
    const key = k => 'preface-'+k;
    const get = k => { try { return localStorage.getItem(key(k)); } catch { return null; } };
    let voice, lang, opened=false, offscreen=false;
    const playing = () => !!pending || !!(voice && !voice.paused && !voice.ended);
    const length = () => Number.isFinite(voice?.duration) ? voice.duration : (isEnglish()?481.645:425.8);
    const resume = () => {
      const t = +(get('lang')===language() ? get('pos') : get('pos-'+language()));
      return Number.isFinite(t) && t>0 && t<length()-.25 ? t : 0;
    };
    function remember() {
      if (!voice || !lang || !voice.readyState) return;
      const t = voice.ended ? 0 : voice.currentTime;
      try {
        localStorage.setItem(key('pos-'+lang), String(t));
        localStorage.setItem(key('pos'),String(t));
        localStorage.setItem(key('lang'),lang);
      } catch {}
    }
    function timeline() {
      const t = voice?.currentTime ?? resume();
      const d = length();
      time.textContent = format(t); total.textContent = format(Math.round(d));
      seek.max = String(d); seek.value = String(t);
      seek.setAttribute('aria-valuetext',format(t)+' / '+total.textContent);
    }
    function resetVoice(persist=true) {
      cancel();
      if (voice) {
        const old = voice;
        if (persist) remember();
        voice = null;
        old.pause(); old.removeAttribute('src'); old.load();
      }
      opened = false;
    }
    function prepareVoice() {
      if (voice && !voice.error) return;
      if (voice) resetVoice();
      lang = language();
      const start = resume();
      const media = new Audio();
      voice = media;
      media.preload = 'none';
      media.src = isEnglish() ? '/doc/am-thanh/mo-dau-en.mp3' : '/doc/am-thanh/mo-dau.m4a?v=c1e724bf03';
      if (start) media.currentTime = start;
      ['loadedmetadata','durationchange','play','playing','pause','ended','timeupdate','seeked'].forEach(type=>{
        media.addEventListener(type, () => {
          if (media !== voice) return;
          if (['timeupdate','seeked','pause','ended'].includes(type)) remember();
          if (type==='timeupdate') timeline(); else paint();
        });
      });
    }
    function speak() {
      if (cancel()) return;
      if (voice && !voice.paused) { voice.pause(); return; }
      prepareVoice();
      opened = true;
      const selected = voice;
      if (voice.ended) voice.currentTime = 0;
      narrate(voice).catch(e => {
        if (selected!==voice || e.name==='AbortError') return;
        message(tr('Chạm Nghe để thử lại.','Tap to try again.'));
        paint();
      });
      paint();
    }
    function jump(t) {
      if (!voice) return;
      voice.currentTime = Math.max(0,Math.min(length(),t));
      timeline();remember();
    }
    listen.onclick = speak;
    seek.oninput = () => jump(+seek.value);
    back.onclick = () => jump(voice.currentTime-10);
    forward.onclick = () => jump(voice.currentTime+10);
    const floating = document.createElement('button');
    floating.type = 'button'; floating.className = 'ttw-floating'; floating.hidden=true;
    floating.innerHTML = '<svg aria-hidden="true" viewBox="0 0 16 16"><path d="M5 2v12m6-12v12" stroke-width="3"/></svg><span></span>';
    floating.onclick = () => { if (track || preparing) button.click(); else if (playing()) speak(); };
    document.body.append(floating);
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(([entry])=>{offscreen=!entry.isIntersecting;paint();}).observe(home);
    }
    refreshHome = () => {
      if (voice && lang!==language()) { resetVoice(); message(''); }
      const active = playing();
      listen.classList.toggle('ttw-speaking',active);
      const t = voice && !voice.ended ? voice.currentTime : voice ? 0 : resume();
      listen.querySelector('span').textContent = active ? tr('Tạm dừng','Pause')
        : t>0 ? tr('Nghe tiếp','Resume preface') : tr('Nghe Lời mở đầu','Listen to preface');
      listen.title = tr('Lời mở đầu · Tiếng Việt','Preface · English');
      transport.hidden = !opened;
      back.setAttribute('aria-label',tr('Lùi 10 giây','Back 10 seconds'));
      forward.setAttribute('aria-label',tr('Tiến 10 giây','Forward 10 seconds'));
      seek.setAttribute('aria-label',tr('Tua Lời mở đầu','Seek in preface'));
      floating.hidden = !(offscreen && (track || preparing || active));
      floating.querySelector('span').textContent = active ? tr('Tạm dừng','Pause') : tr('Tắt nhạc','Stop music');
      timeline();
    };
    currentVoice = () => voice;
    home.hidden = false;
    window.addEventListener('pagehide',remember);
    window.addEventListener('pageshow', e=>{if(e.persisted){resetVoice(false);paint();}});
  }
  addEventListener('pagehide', () => {
    disarm();
    cancel();
    currentVoice()?.pause();
    if (track) saveMusic(musicPosition());
    stopMusic(0, true);
  });
  document.addEventListener('DOMContentLoaded', autoStart);
  addEventListener('pageshow', autoStart);
  paint();
})();
