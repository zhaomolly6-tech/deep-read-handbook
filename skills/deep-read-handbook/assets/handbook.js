/* 阅读手册前端：视图切换、进度、反馈与划线、一键复制 */
(function(){
  var BOOK_KEY = document.body.dataset.key || 'drhb';
  var NOTES_KEY = BOOK_KEY + '-notes';
  var DONE_KEY = BOOK_KEY + '-done';
  var SENT_KEY = BOOK_KEY + '-sent';
  var TAGS = ['疑问','不同意','想多读','记一句'];

  function load(k, d){ try{ var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; }catch(e){ return d; } }
  function save(k, v){ localStorage.setItem(k, JSON.stringify(v)); }

  /* ---------- 视图切换 ---------- */
  var views = document.querySelectorAll('.view');
  function route(){
    var h = (location.hash || '#day-1').replace('#','');
    var id = 'day-' + parseInt(h.replace('day-',''),10) || 1;
    if(h === 'schedule' || h === 'notes') id = h;
    if(!document.getElementById(id)) id = 'day-1';
    views.forEach(function(v){ v.classList.toggle('active', v.id === id); });
    window.scrollTo(0,0);
    renderDone();
  }
  window.addEventListener('hashchange', route);

  /* ---------- 进度 ---------- */
  function renderDone(){
    var done = load(DONE_KEY, {});
    var total = document.querySelectorAll('.dayview').length;
    var n = 0, lastDone = 0;
    document.querySelectorAll('.dayview').forEach(function(v){
      var d = +v.dataset.day;
      var isDone = !!done[d];
      if(isDone){ n++; if(d > lastDone) lastDone = d; }
      var b = v.querySelector('.done');
      if(b){ b.classList.toggle('on', isDone); b.textContent = isDone ? '✓ 今天已读完' : '标记今天已读完'; }
      var bar = v.querySelector('.bar i');
      if(bar){ bar.style.width = (Math.max(d, n ? d : 1) / (window.TOTAL_DAYS || 28) * 100) + '%'; }
    });
    document.querySelectorAll('.days li[data-day]').forEach(function(li){
      li.classList.toggle('is-done', !!done[+li.dataset.day]);
    });
  }
  document.addEventListener('click', function(e){
    var b = e.target.closest('.done');
    if(!b) return;
    var v = b.closest('.dayview');
    var d = +v.dataset.day;
    var done = load(DONE_KEY, {});
    done[d] = done[d] ? 0 : 1;
    save(DONE_KEY, done);
    renderDone();
  });

  /* ---------- 笔记 ---------- */
  function notes(){ return load(NOTES_KEY, []); }
  function addNote(n){
    var a = notes(); n.id = Date.now() + '' + Math.floor(Math.random()*1000); n.ts = n.ts || Date.now();
    a.push(n); save(NOTES_KEY, a); renderNotes(); renderCounts();
  }
  function renderCounts(){
    var a = notes();
    document.querySelectorAll('.fb-btn[data-m]').forEach(function(b){
      var c = a.filter(function(n){ return n.m === b.dataset.m; }).length;
      var el = b.parentNode.querySelector('.fb-count');
      if(el) el.textContent = c ? c + ' 条' : '';
    });
  }
  function esc(s){ return String(s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function renderNotes(){
    var host = document.getElementById('notes-list');
    if(!host) return;
    var a = notes().slice().sort(function(x,y){ return x.ts - y.ts; });
    if(!a.length){ host.innerHTML = '<p class="notes-empty">还没有笔记。读的时候，点任意模块右下角的「说一句」，或选中一段原文点「记一句」。</p>'; return; }
    host.innerHTML = a.map(function(n){
      return '<div class="entry" data-id="'+n.id+'"><div class="eh"><b>第'+n.d+'天 · '+esc(n.mn)+'</b>'+(n.tag?'<span>'+esc(n.tag)+'</span>':'')+'<span>'+new Date(n.ts).toLocaleDateString('zh-CN')+'</span><button class="del" data-id="'+n.id+'">删除</button></div>'+(n.quote?'<blockquote>'+esc(n.quote)+'</blockquote>':'')+(n.text?'<p>'+esc(n.text)+'</p>':'')+'</div>';
    }).join('');
  }
  document.addEventListener('click', function(e){
    var del = e.target.closest('.del');
    if(del){ save(NOTES_KEY, notes().filter(function(n){ return n.id !== del.dataset.id; })); renderNotes(); renderCounts(); }
  });

  /* 反馈表单 */
  document.addEventListener('click', function(e){
    var b = e.target.closest('.fb-btn[data-m]');
    if(!b) return;
    var f = b.closest('.mod').querySelector('.fb-form');
    var open = f.classList.toggle('open');
    b.classList.toggle('on', open);
    if(open){ f.querySelector('textarea').focus(); }
  });
  document.addEventListener('click', function(e){
    var c = e.target.closest('.chip');
    if(!c) return;
    c.parentNode.querySelectorAll('.chip').forEach(function(x){ x.classList.toggle('on', x === c); });
  });
  document.addEventListener('click', function(e){
    var s = e.target.closest('.fb-save');
    if(!s) return;
    var f = s.closest('.fb-form');
    var m = f.dataset.m, ta = f.querySelector('textarea');
    var chip = f.querySelector('.chip.on');
    var text = ta.value.trim();
    if(!text){ ta.focus(); return; }
    addNote({ d:+f.dataset.d, m:m, mn:f.dataset.mn, tag:chip ? chip.textContent : '', text:text });
    ta.value = ''; f.classList.remove('open');
    var btn = f.parentNode.querySelector('.fb-btn'); if(btn) btn.classList.remove('on');
  });

  /* 划线 */
  var pop = document.getElementById('selpop');
  var pendingQuote = null;
  function hidePop(){ if(pop) pop.style.display = 'none'; pendingQuote = null; }
  document.addEventListener('selectionchange', function(){
    var sel = window.getSelection();
    if(!sel || sel.isCollapsed || !sel.rangeCount){ hidePop(); return; }
    var node = sel.anchorNode; var orig = node && (node.nodeType === 3 ? node.parentNode : node).closest('.orig');
    if(!orig){ hidePop(); return; }
    var text = sel.toString().trim();
    if(text.length < 4){ hidePop(); return; }
    var v = orig.closest('.dayview'); if(!v){ hidePop(); return; }
    var r = sel.getRangeAt(0).getBoundingClientRect();
    var mod = orig.closest('.mod');
    pendingQuote = { d:+v.dataset.day, m:'d'+v.dataset.day+'-quote', mn:'划线', tag:'记一句', quote:text };
    pop.textContent = '记一句';
    pop.style.display = 'block';
    pop.style.left = Math.min(window.innerWidth - 100, Math.max(8, r.left + r.width/2 - 40)) + 'px';
    pop.style.top = Math.max(8, r.top - 44) + 'px';
    pop.style.position = 'fixed';
  });
  document.addEventListener('click', function(e){
    if(e.target !== pop) return;
    if(pendingQuote){ addNote(pendingQuote); }
    hidePop(); window.getSelection().removeAllRanges();
  });

  /* 复制 */
  function buildReply(onlyNew){
    var a = notes().slice().sort(function(x,y){ return x.ts - y.ts; });
    var sent = +(localStorage.getItem(SENT_KEY) || 0);
    if(onlyNew) a = a.filter(function(n){ return n.ts > sent; });
    if(!a.length) return '';
    var fb = a.filter(function(n){ return n.mn !== '划线'; }), q = a.filter(function(n){ return n.mn === '划线'; });
    var s = '# Re: ' + (document.body.dataset.title || '阅读手册') + '\n';
    if(fb.length){ s += '## 反馈\n'; fb.forEach(function(n){ s += '- [第'+n.d+'天 · '+n.mn+(n.tag?'｜'+n.tag:'')+'] '+(n.quote?'"'+n.quote+'" —— ':'')+n.text+'\n'; }); }
    if(q.length){ s += '## 划线\n'; q.forEach(function(n){ s += '- "'+n.quote+'" —— 第'+n.d+'天\n'; }); }
    var done = load(DONE_KEY, {}), ds = [];
    Object.keys(done).forEach(function(k){ if(done[k]) ds.push(+k); });
    if(ds.length) s += '## 进度\n已读完：第' + ds.sort(function(a,b){return a-b;}).join('、') + '天\n';
    return s;
  }
  document.addEventListener('click', function(e){
    var b = e.target.closest('[data-copy]');
    if(!b) return;
    var onlyNew = b.dataset.copy === 'new';
    var txt = buildReply(onlyNew);
    if(!txt){ alert(onlyNew ? '没有新的笔记。' : '还没有笔记。'); return; }
    var done = function(){ b.textContent = '已复制 ✓'; setTimeout(function(){ b.textContent = b.dataset.label; }, 1500); };
    if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(txt).then(done, function(){ fallback(); }); } else fallback();
    function fallback(){ var t = document.createElement('textarea'); t.value = txt; document.body.appendChild(t); t.select(); document.execCommand('copy'); document.body.removeChild(t); done(); }
    localStorage.setItem(SENT_KEY, Date.now());
    b.dataset.label = b.textContent;
  });

  /* ---------- 听书模式（驾驶模式） ---------- */
  /* 优先播放「整日单文件」：模块切换只是同一个 <audio> 内 seek，不换 src，
     所以模块之间能无缝自动连播，不受移动端「非手势不能 play()」的限制。
     没有整日 url 的旧数据退回逐模块播放。 */
  var LISTEN_KEY = BOOK_KEY + '-listen';
  var LPEND_KEY = BOOK_KEY + '-lpend';
  var AUDIO = window.AUDIO || {};
  var drive = document.getElementById('drive');
  var dvAudio = new Audio();
  dvAudio.preload = 'auto';
  var dv = {day:0, idx:0, seek:null, wasPlaying:false, saveAt:0, lock:null, single:false};

  function adOf(day){ return AUDIO[day] || AUDIO[String(day)] || null; }
  function fmtT(s){ s = Math.max(0, Math.floor(s||0)); var m = Math.floor(s/60), x = s%60; return (m<10?'0':'')+m+':'+(x<10?'0':'')+x; }
  function pendAll(){ return load(LPEND_KEY, []); }
  function absOf(a, idx, t){ return (a.modules[idx].start || 0) + (t || 0); }
  function idxAt(a, t){
    for(var i = a.modules.length - 1; i >= 0; i--){ if(t >= (a.modules[i].start || 0) - 0.05) return i; }
    return 0;
  }
  function relOf(a, idx, t){ return Math.max(0, t - (a.modules[idx].start || 0)); }

  function dvUpdateCTA(){
    document.querySelectorAll('.listen-cta').forEach(function(b){
      var day = +b.dataset.day, a = adOf(day); if(!a) return;
      var bk = load(LISTEN_KEY, null);
      var total = a.dur || a.modules.reduce(function(s,m){ return s + (m.dur||0); }, 0);
      var mins = Math.max(1, Math.round(total / 60));
      if(bk && bk.day === day && (bk.idx > 0 || bk.t > 3)){
        var m = a.modules[Math.min(bk.idx, a.modules.length - 1)];
        b.innerHTML = '▶ 继续听书 · ' + esc(String(m.title).split(' · ')[0]) + ' · ' + fmtT(bk.t) + '<small>' + a.modules.length + ' 段 · 约 ' + mins + ' 分钟</small>';
      } else {
        b.innerHTML = '🎧 听书模式<small>' + a.modules.length + ' 段 · 约 ' + mins + ' 分钟</small>';
      }
    });
  }
  function dvSetMeta(){
    var a = adOf(dv.day), m = a.modules[dv.idx];
    document.getElementById('dvDay').textContent = '第 ' + dv.day + ' 天';
    var v = document.getElementById('day-' + dv.day), h1 = v ? v.querySelector('h1') : null;
    document.getElementById('dvTitle').textContent = h1 ? h1.textContent : '';
    document.getElementById('dvIdx').textContent = (dv.idx + 1) + ' / ' + a.modules.length;
    document.getElementById('dvMod').textContent = m.title;
    dvUpdatePlay();
  }
  function dvUpdatePlay(){
    var b = document.getElementById('dvPlay');
    var playing = !dvAudio.paused && !dvAudio.ended;
    b.querySelector('i').textContent = playing ? '⏸' : '▶';
    b.querySelector('span').textContent = playing ? '暂停' : '播放';
  }
  function dvUpdateProgress(){
    var a = adOf(dv.day); if(!a) return;
    var m = a.modules[dv.idx], t = dv.single ? relOf(a, dv.idx, dvAudio.currentTime || 0) : (dvAudio.currentTime || 0);
    var d = m.dur || 0;
    document.getElementById('dvBar').style.width = (d ? Math.min(100, t / d * 100) : 0) + '%';
    document.getElementById('dvTime').textContent = fmtT(t) + ' / ' + fmtT(d);
  }
  function dvBookmark(force){
    var now = Date.now();
    if(!force && now - dv.saveAt < 1500) return;
    dv.saveAt = now;
    var a = adOf(dv.day), cur = dvAudio.currentTime || 0;
    save(LISTEN_KEY, {day: dv.day, idx: dv.idx, t: dv.single ? relOf(a, dv.idx, cur) : cur,
                      abs: dv.single ? cur : null, ts: now});
  }
  /* 跳到某模块的某秒。single：同一个文件内 seek；否则换 src。 */
  function dvLoad(idx, t, play){
    var a = adOf(dv.day), m = a.modules[idx];
    idx = Math.max(0, Math.min(a.modules.length - 1, idx));
    dv.idx = idx;
    if(dv.single){
      var target = absOf(a, idx, t || 0);
      try{ dvAudio.currentTime = target; }catch(e){ dv.seek = target; }
      dvSetMeta(); dvUpdateProgress(); dvUpdateExit();
      if(play) dvPlayNow();
    } else {
      dv.seek = t || 0;
      dvAudio.src = m.url;
      dvSetMeta(); dvUpdateProgress(); dvUpdateExit();
      if(play) dvPlayNow();
    }
    dvBookmark(true);
  }
  function dvPlayNow(){
    var p = dvAudio.play();
    if(p && p.catch) p.catch(function(){ dvUpdatePlay(); });
  }
  dvAudio.addEventListener('loadedmetadata', function(){
    if(dv.seek != null){ try{ dvAudio.currentTime = dv.seek; }catch(e){} dv.seek = null; dvUpdateProgress(); }
    if(!dvAudio.paused) dvSetMeta();
    dvUpdatePlay();
  });
  dvAudio.addEventListener('timeupdate', function(){
    var a = adOf(dv.day); if(!a) return;
    if(dv.single){
      var i = idxAt(a, dvAudio.currentTime || 0);
      if(i !== dv.idx){ dv.idx = i; dvSetMeta(); }
    }
    dvUpdateProgress(); dvBookmark();
  });
  dvAudio.addEventListener('play', dvUpdatePlay);
  dvAudio.addEventListener('pause', function(){ dvUpdatePlay(); dvBookmark(true); });
  dvAudio.addEventListener('ended', function(){
    var a = adOf(dv.day);
    if(dv.single || dv.idx >= a.modules.length - 1){
      dvUpdatePlay(); dvBookmark(true);
      document.getElementById('dvIdx').textContent = '今天听完了 ✓';
      return;
    }
    dvLoad(dv.idx + 1, 0, true);   /* 旧数据：换 src 自动续播；若被浏览器拦下，播放键会变回 ▶ */
  });
  function dvJump(delta){
    var a = adOf(dv.day);
    var playing = !dvAudio.paused && !dvAudio.ended;
    if(dv.single){
      var total = a.dur || a.modules.reduce(function(s,m){ return s + (m.dur||0); }, 0);
      var target = Math.max(0, Math.min(total - 0.3, (dvAudio.currentTime || 0) + delta));
      try{ dvAudio.currentTime = target; }catch(e){}
      dvBookmark(true);
      return;
    }
    var n = a.modules.length, idx = dv.idx, t = (dvAudio.currentTime || 0) + delta;
    while(t < 0 && idx > 0){ idx--; t += a.modules[idx].dur || 0; }
    while(idx < n - 1 && t > (a.modules[idx].dur || 0)){ t -= a.modules[idx].dur || 0; idx++; }
    if(t < 0) t = 0;
    if(idx === dv.idx){ dvAudio.currentTime = t; dvUpdateProgress(); dvBookmark(true); }
    else dvLoad(idx, t, playing);
  }
  function dvOpen(day){
    var a = adOf(day); if(!a) return;
    dv.day = day; dv.single = !!a.url;
    var bk = load(LISTEN_KEY, null), idx = 0, t = 0;
    if(bk && bk.day === day && bk.idx < a.modules.length){ idx = bk.idx; t = bk.t || 0; }
    drive.hidden = false; document.body.classList.add('dv-open');
    if(dv.single){
      dvAudio.src = a.url;
      dv.seek = (bk && bk.day === day && bk.abs != null) ? bk.abs : absOf(a, idx, t);
      dv.idx = idx; dvSetMeta(); dvUpdateExit();
      dvPlayNow(); dvBookmark(true);
    } else {
      dvLoad(idx, t, true);
    }
    try{ if(navigator.wakeLock && navigator.wakeLock.request){ navigator.wakeLock.request('screen').then(function(l){ dv.lock = l; }).catch(function(){}); } }catch(e){}
  }
  function dvClose(){
    drive.hidden = true; document.body.classList.remove('dv-open');
    if(dv.lock){ try{ dv.lock.release(); }catch(e){} dv.lock = null; }
    dvUpdateCTA();
  }
  document.addEventListener('click', function(e){
    var cta = e.target.closest('.listen-cta'); if(!cta) return;
    e.preventDefault(); dvOpen(+cta.dataset.day);
  });
  document.getElementById('dvPlay').addEventListener('click', function(){
    if(dvAudio.ended || (!dv.single && dvAudio.currentTime >= (dvAudio.duration || 1e9))) dvAudio.currentTime = 0;
    if(dvAudio.paused) dvPlayNow(); else dvAudio.pause();
  });
  document.getElementById('dvPrev').addEventListener('click', function(){
    /* 当前模块已听超过 5 秒时，上一段 = 回到本段开头（像音乐播放器），否则跳上一模块 */
    var a = adOf(dv.day), cur = dv.single ? relOf(a, dv.idx, dvAudio.currentTime || 0) : (dvAudio.currentTime || 0);
    dvLoad(cur > 5 ? dv.idx : dv.idx - 1, 0, true);
  });
  document.getElementById('dvNext').addEventListener('click', function(){ dvLoad(dv.idx + 1, 0, true); });
  document.getElementById('dvBack').addEventListener('click', function(){ dvJump(-15); });
  document.getElementById('dvFwd').addEventListener('click', function(){ dvJump(15); });

  /* 记一句 / 问一下 */
  var sheet = document.getElementById('dvSheet'), dvTxt = document.getElementById('dvText');
  function dvUpdateExit(){
    var p = pendAll();
    document.getElementById('dvExit').textContent = p.length ? '退出并复制 · ' + p.length + ' 条' : '退出';
  }
  document.getElementById('dvNote').addEventListener('click', function(){
    var a = adOf(dv.day), m = a.modules[dv.idx];
    dv.wasPlaying = !dvAudio.paused && !dvAudio.ended;
    dvAudio.pause();
    document.getElementById('dvAnchor').textContent = m.title + ' · ' + fmtT(relOf(a, dv.idx, dvAudio.currentTime || 0));
    sheet.hidden = false;
    setTimeout(function(){ dvTxt.focus(); }, 60);
  });
  document.getElementById('dvCancel').addEventListener('click', function(){
    sheet.hidden = true;
    if(dv.wasPlaying) dvPlayNow();
  });
  document.getElementById('dvSave').addEventListener('click', function(){
    var text = dvTxt.value.trim(); if(!text){ dvTxt.focus(); return; }
    var a = adOf(dv.day), m = a.modules[dv.idx], p = pendAll();
    p.push({id: 'L' + Date.now(), day: dv.day, mod: m.title, at: Math.round(relOf(a, dv.idx, dvAudio.currentTime || 0)), text: text, ts: Date.now()});
    save(LPEND_KEY, p);
    dvTxt.value = ''; sheet.hidden = true;
    dvUpdateExit();
    dvPlayNow();
  });

  /* 退出并复制 */
  function copyText(txt, ok){
    function fb(){ var t = document.createElement('textarea'); t.value = txt; document.body.appendChild(t); t.select(); try{ document.execCommand('copy'); }catch(e){} document.body.removeChild(t); ok(); }
    if(navigator.clipboard && navigator.clipboard.writeText){ navigator.clipboard.writeText(txt).then(ok, fb); } else fb();
  }
  function buildListenReply(p){
    var s = '# 听书提问 · ' + (document.body.dataset.title || '阅读手册') + '\n';
    p.slice().sort(function(a,b){ return a.ts - b.ts; }).forEach(function(x){
      s += '- [第' + x.day + '天 · ' + x.mod + ' · ' + fmtT(x.at) + '] ' + x.text + '\n';
    });
    return s;
  }
  function leavePage(){
    try{ window.close(); }catch(e){}
    setTimeout(function(){ if(!document.hidden) history.back(); }, 200);
  }
  document.getElementById('dvExit').addEventListener('click', function(){
    var p = pendAll();
    dvAudio.pause(); dvBookmark(true);
    if(!p.length){ dvClose(); leavePage(); return; }
    copyText(buildListenReply(p), function(){
      save(LPEND_KEY, []);
      dvClose();
      document.getElementById('dvDoneT').textContent = '已复制 ' + p.length + ' 条，去豆包粘贴发送';
      document.getElementById('dvDoneS').textContent = '豆包回答后，再打开这一页点「听书」，会从刚才被打断的那一句接着读。';
      document.getElementById('dvDone').hidden = false;
    });
    dvUpdateExit();
  });
  document.getElementById('dvBack2').addEventListener('click', function(){
    document.getElementById('dvDone').hidden = true;
    leavePage();
  });

  /* ---------- 启动 ---------- */
  document.querySelectorAll('[data-copy]').forEach(function(b){ b.dataset.label = b.textContent; });
  renderNotes(); renderCounts(); route();
  dvUpdateCTA(); dvUpdateExit();
})();
