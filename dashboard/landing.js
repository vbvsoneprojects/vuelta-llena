/* Landing de Vuelta Llena.
   Un solo lienzo 3D fijo detrás del texto. Al bajar, la cámara, el cielo y el camión cambian según la sección:
   el camión sale vacío, los mensajes del grupo giran a su alrededor, el agente separa las cargas y las sube,
   y la vuelta queda llena. Three.js va incluido en /static/vendor, no necesita internet. */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt));
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ───────────── Página: secciones, progreso, cifras y chat ───────────── */

const secs = $$('.sec');
const N = secs.length;

// p = 0 … N-1: en qué punto del recorrido va el scroll (el centro de la pantalla cruza el centro de cada sección)
function progress() {
  const mid = innerHeight / 2;
  const d = secs.map(s => { const r = s.getBoundingClientRect(); return r.top + r.height / 2 - mid; });
  if (d[0] >= 0) return 0;
  for (let i = 0; i < N - 1; i++) {
    if (d[i] <= 0 && d[i + 1] > 0) return i + -d[i] / (d[i + 1] - d[i]);
  }
  return N - 1;
}

const dots = $('#dots');
secs.forEach((s) => {
  const a = document.createElement('a');
  a.href = '#' + s.id;
  a.setAttribute('aria-label', s.querySelector('.eyebrow')?.textContent || s.id);
  dots.append(a);
});
const dotEls = $$('a', dots);
function paintDots() {
  const k = Math.round(progress());
  dotEls.forEach((d, i) => d.classList.toggle('on', i === k));
}
addEventListener('scroll', () => requestAnimationFrame(paintDots), { passive: true });
addEventListener('resize', paintDots);
paintDots();

// Las secciones aparecen al entrar en pantalla
const reveal = new IntersectionObserver((es) => es.forEach(e => { if (e.isIntersecting) e.target.classList.add('in'); }), { threshold: 0.25 });
secs.forEach(s => reveal.observe(s));

// Cifras que suben hasta su valor
const fmt = (v, dec) => v.toLocaleString('es-CL', { minimumFractionDigits: dec, maximumFractionDigits: dec });
function countUp(el) {
  const to = parseFloat(el.dataset.count), from = parseFloat(el.dataset.from || 0), dec = +el.dataset.dec || 0;
  const pre = el.dataset.pre || '', suf = el.dataset.suf || '';
  if (reduce) { el.textContent = pre + fmt(to, dec) + suf; return; }
  const t0 = performance.now(), dur = 1500;
  const tick = (now) => {
    const k = clamp((now - t0) / dur), e = 1 - Math.pow(1 - k, 3);
    el.textContent = pre + fmt(lerp(from, to, e), dec) + suf;
    if (k < 1) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
const counters = new IntersectionObserver((es) => es.forEach(e => {
  if (e.isIntersecting) { countUp(e.target); counters.unobserve(e.target); }
}), { threshold: 0.6 });
$$('[data-count]').forEach(el => {
  if (!reduce) el.textContent = (el.dataset.pre || '') + fmt(parseFloat(el.dataset.from || 0), +el.dataset.dec || 0) + (el.dataset.suf || '');
  counters.observe(el);
});

// Conversación de ejemplo: se escribe sola cuando la sección está a la vista y se reinicia al salir
const msgs = $$('#chat .m');
const TIMES = [300, 1500, 3000, 4500, 5500, 7000, 8500, 9700];
let timers = [];
function playChat() {
  stopChat();
  if (reduce) { msgs.forEach(m => m.classList.add('show')); return; }
  msgs.forEach((m, i) => timers.push(setTimeout(() => m.classList.add('show'), TIMES[i] ?? 1000 * i)));
}
function stopChat() { timers.forEach(clearTimeout); timers = []; msgs.forEach(m => m.classList.remove('show')); }
new IntersectionObserver((es) => es.forEach(e => e.isIntersecting ? playChat() : stopChat()), { threshold: 0.45 }).observe($('#phone'));

// Enlace al bot de Telegram si el servidor lo tiene activo
fetch('/api/config').then(r => r.json()).then(c => {
  if (c && c.bot) { const a = $('#bot-link'); a.href = 'https://t.me/' + c.bot; a.target = '_blank'; a.rel = 'noopener'; a.hidden = false; }
}).catch(() => {});

/* ───────────── Escena 3D ───────────── */

function webglOk() {
  try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; }
}
const T = await import('/static/vendor/three.module.js').catch(() => null);
if (!T || !webglOk()) document.body.classList.add('nogl');
else { try { initScene(T); } catch (e) { console.error('Escena 3D', e); document.body.classList.add('nogl'); } }

function initScene(T) {
  const canvas = $('#gl');
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));

  const scene = new T.Scene();
  scene.fog = new T.Fog('#ff9a5a', 30, 270);   // el color se actualiza en cada cuadro con el del horizonte
  const camera = new T.PerspectiveCamera(42, 1, 0.1, 900);

  /* Estados por sección: cámara, velocidad, carga del camión, mensajes y paleta del cielo */
  const PAL = {
    dusk:  { top: '#2a3560', hor: '#ff9a5a', key: '#ffa970', ki: 2.4, hi: 1.0, sun: 1,  stars: .2,  hl: .45 },
    deep:  { top: '#141d3a', hor: '#d9603e', key: '#ff8a5c', ki: 1.8, hi: .8,  sun: .9, stars: .5,  hl: .7 },
    night: { top: '#04070f', hor: '#16263d', key: '#7b97d0', ki: .9,  hi: .55, sun: 0,  stars: 1,   hl: 1 },
    dawn:  { top: '#34528a', hor: '#ffbf86', key: '#ffd2a0', ki: 2.6, hi: 1.1, sun: 1,  stars: .15, hl: .3 },
  };
  for (const k in PAL) { PAL[k].topC = new T.Color(PAL[k].top); PAL[k].horC = new T.Color(PAL[k].hor); PAL[k].keyC = new T.Color(PAL[k].key); }
  // sr: cuánto se corre la escena para dejar libre el texto (1 = a la derecha, o hacia arriba en celular)
  const S = [
    { cam: [9, 3, 17],        look: [0, 1.9, -2],   speed: 1,   load: 0, chat: 0, sort: 0, sr: 1, tone: 'dusk' },
    { cam: [20, 3.4, 1],      look: [0, 2, .5],     speed: .7,  load: 0, chat: 0, sort: 0, sr: 1, tone: 'deep' },
    { cam: [18, 6.5, 6],      look: [0, 3.6, 0],    speed: .8,  load: 0, chat: 0, sort: 0, sr: 1, tone: 'deep' },
    { cam: [1.5, 6.4, 20],    look: [0, 3.4, -3],   speed: .5,  load: 0, chat: 1, sort: 0, sr: 1, tone: 'deep' },
    { cam: [-13, 3.6, 12],    look: [0, 2, 0],      speed: 1.1, load: 1, chat: 1, sort: 1, sr: 1, tone: 'night' },
    { cam: [0, 11, 18],       look: [0, 0, -8],     speed: 1.3, load: 1, chat: 0, sort: 1, sr: 0, tone: 'night' },
    { cam: [-7.5, 2.5, -17],  look: [0, 2, -2],     speed: 1.2, load: 1, chat: 0, sort: 1, sr: 1, tone: 'night' },
    { cam: [15, 3.8, -9],     look: [0, 2, 0],      speed: 1,   load: 1, chat: 0, sort: 1, sr: 1, tone: 'deep' },
    { cam: [5, 2.8, 18],       look: [0, 2.2, -3],   speed: .5,  load: 1, chat: 0, sort: 1, sr: 1, tone: 'dawn' },
  ];

  /* Cielo */
  const skyMat = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new T.Color() }, hor: { value: new T.Color() } },
    vertexShader: [
      'varying vec3 vP;',
      'void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    ].join('\n'),
    fragmentShader: [
      'uniform vec3 top;',
      'uniform vec3 hor;',
      'varying vec3 vP;',
      'void main(){',
      '  float h = clamp(normalize(vP).y, 0.0, 1.0);',
      '  gl_FragColor = vec4(mix(hor, top, pow(h, 0.5)), 1.0);',
      '  #include <colorspace_fragment>',
      '}',
    ].join('\n'),
  });
  const sky = new T.Mesh(new T.SphereGeometry(800, 24, 16), skyMat);
  sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky);

  const stars = (() => {
    const n = 700, a = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const u = Math.random() * Math.PI * 2, y = .04 + Math.random() * .96, r = Math.sqrt(1 - y * y);
      a.set([Math.cos(u) * r * 700, y * 700, Math.sin(u) * r * 700], i * 3);
    }
    const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(a, 3));
    const m = new T.PointsMaterial({ color: 0xffffff, size: 1.8, sizeAttenuation: false, transparent: true, opacity: 0, depthWrite: false, fog: false });
    const p = new T.Points(g, m); p.frustumCulled = false; scene.add(p); return p;
  })();

  const sun = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256;
    const x = c.getContext('2d'), g = x.createRadialGradient(128, 128, 0, 128, 128, 128);
    g.addColorStop(0, 'rgba(255,244,214,1)'); g.addColorStop(.12, 'rgba(255,214,150,.95)');
    g.addColorStop(.3, 'rgba(255,150,80,.4)'); g.addColorStop(1, 'rgba(255,120,60,0)');
    x.fillStyle = g; x.fillRect(0, 0, 256, 256);
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace;
    const m = new T.SpriteMaterial({ map: t, transparent: true, depthWrite: false, blending: T.AdditiveBlending, fog: false });
    const s = new T.Sprite(m); s.scale.set(380, 380, 1); s.position.set(0, 40, -520); scene.add(s); return s;
  })();

  /* Cordillera lejana (dos capas) */
  function ridge(z, base, amp, seed, mat) {
    const s = new T.Shape(); s.moveTo(-700, -40);
    for (let x = -700; x <= 700; x += 14) {
      const w = sstep(0, 220, Math.abs(x));                       // valle al centro, por donde sigue el camino
      const r = Math.abs(Math.sin(x * .011 + seed)) * .6 + Math.abs(Math.sin(x * .027 + seed * 2)) * .3 + Math.abs(Math.sin(x * .061 + seed * 3)) * .1;
      s.lineTo(x, base + (amp * r + 8) * (.15 + .85 * w));
    }
    s.lineTo(700, -40);
    const m = new T.Mesh(new T.ShapeGeometry(s), mat); m.position.z = z; m.frustumCulled = false; scene.add(m); return m;
  }
  const ridgeMatA = new T.MeshBasicMaterial({ color: 0x223, fog: false });
  const ridgeMatB = new T.MeshBasicMaterial({ color: 0x112, fog: false });
  ridge(-470, 0, 150, 1.3, ridgeMatA);
  ridge(-390, 0, 100, 4.1, ridgeMatB);

  /* Luces */
  const hemi = new T.HemisphereLight(0xffc29a, 0x142019, 1);
  const key = new T.DirectionalLight(0xffa970, 2.4); key.position.set(-25, 20, -40);
  const fill = new T.DirectionalLight(0xc4d6ff, 1.4); fill.position.set(20, 14, 30);
  const head = new T.SpotLight(0xfff6e4, 0, 70, .3, .7, 1.2); head.position.set(0, 1.5, -6.3); head.target.position.set(0, 0, -45);
  scene.add(hemi, key, fill, head, head.target);

  /* Mundo que pasa: terreno en baldosas, camino, líneas, postes y letrero */
  const world = new T.Group(); scene.add(world);
  const TL = 200;
  const terrainGeo = (() => {
    const SX = 60, SZ = 48, W = 260;
    const g = new T.PlaneGeometry(W, TL, SX, SZ); g.rotateX(-Math.PI / 2);
    const pos = g.attributes.position, col = new Float32Array(pos.count * 3), k = 2 * Math.PI / TL, c = new T.Color();
    const cLow = new T.Color('#1b2b24'), cMid = new T.Color('#4a4034'), cHigh = new T.Color('#6e7178'), cSnow = new T.Color('#dfe7f0');
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i), ax = Math.abs(x);
      const ix = i % (SX + 1), iz = Math.floor(i / (SX + 1)) % SZ;                 // la última fila repite la primera: la baldosa cierra sin costura
      const rnd = (Math.sin(ix * 127.1 + iz * 311.7) * 43758.5453) % 1, r = Math.abs(rnd);
      const n = .5 + .5 * (Math.sin(z * k * 3 + x * .045) * .5 + Math.sin(z * k * 5 + x * .1 + 1.3) * .3 + Math.sin(z * k * 8 - x * .16 + .7) * .2);
      const n2 = .5 + .5 * (Math.sin(z * k * 2 + x * .03 + 2) * .6 + Math.sin(z * k * 7 + x * .13) * .4);
      let h = sstep(8.5, 34, ax) * (2.5 + ax * .1) * (.3 + n) + sstep(45, 125, ax) * (16 + 50 * n2);
      h = h > 0 ? h * (.85 + .3 * r) : 0;
      if (ax < 8.6) h = -.25;
      pos.setY(i, h);
      if (h <= 0) c.copy(cLow); else if (h < 22) c.copy(cLow).lerp(cMid, h / 22); else if (h < 52) c.copy(cMid).lerp(cHigh, (h - 22) / 30); else c.copy(cHigh).lerp(cSnow, clamp((h - 52) / 14));
      c.multiplyScalar(.88 + .24 * r);
      col.set([c.r, c.g, c.b], i * 3);
    }
    g.setAttribute('color', new T.BufferAttribute(col, 3));
    g.computeVertexNormals();
    return g;
  })();
  const terrainMat = new T.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 1, metalness: 0 });
  const nightTint = new T.Color('#7186b8');
  const tiles = [-2, -1, 0].map(j => { const m = new T.Mesh(terrainGeo, terrainMat); world.add(m); return { m, j }; });

  const road = new T.Mesh(new T.PlaneGeometry(8.4, 360).rotateX(-Math.PI / 2), new T.MeshStandardMaterial({ color: 0x23292c, roughness: .92 }));
  road.position.set(0, 0, -150); scene.add(road);
  const paint = new T.MeshStandardMaterial({ color: 0xe9efe9, emissive: 0xe9efe9, emissiveIntensity: .25, roughness: .8 });
  for (const x of [-3.8, 3.8]) { const l = new T.Mesh(new T.BoxGeometry(.16, .06, 360), paint); l.position.set(x, .03, -150); scene.add(l); }
  const dashes = new T.Group(); scene.add(dashes);
  const dashGeo = new T.BoxGeometry(.2, .06, 3.2);
  for (let i = 0; i < 42; i++) { const d = new T.Mesh(dashGeo, paint); d.position.set(0, .03, 22 - i * 9); dashes.add(d); }
  const posts = new T.Group(); scene.add(posts);
  const postGeo = new T.BoxGeometry(.13, 1.1, .13), capGeo = new T.BoxGeometry(.16, .22, .16);
  const postMat = new T.MeshStandardMaterial({ color: 0xdfe6e1, roughness: .7 });
  const capMat = new T.MeshStandardMaterial({ color: 0xff5a1f, emissive: 0xff5a1f, emissiveIntensity: .8 });
  for (let i = 0; i < 21; i++) for (const x of [-5.2, 5.2]) {
    const p = new T.Mesh(postGeo, postMat); p.position.set(x, .55, 22 - i * 18);
    const c = new T.Mesh(capGeo, capMat); c.position.set(x, 1.15, 22 - i * 18); posts.add(p, c);
  }

  /* Letrero verde de autopista */
  const signTex = (() => {
    const c = document.createElement('canvas'); c.width = 1024; c.height = 256;
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4;
    const draw = () => {
      const x = c.getContext('2d'); x.clearRect(0, 0, 1024, 256);
      x.strokeStyle = '#fff'; x.lineWidth = 8; x.strokeRect(10, 10, 1004, 236);
      x.fillStyle = '#fff'; x.textAlign = 'left'; x.textBaseline = 'middle';
      x.font = '900 112px Overpass, Arial, sans-serif'; x.fillText('SAN ANTONIO', 52, 98);
      x.font = '800 70px Overpass, Arial, sans-serif'; x.fillText('115 km', 56, 192);
      x.font = '900 150px Arial, sans-serif'; x.textAlign = 'right'; x.fillText('↑', 970, 130);
      tex.needsUpdate = true;
    };
    draw(); document.fonts?.ready.then(draw).catch(() => {}); return tex;
  })();
  const signs = new T.Group(); scene.add(signs);
  const steel = new T.MeshStandardMaterial({ color: 0x59656a, roughness: .6, metalness: .4 });
  function gantry() {
    const g = new T.Group();
    for (const x of [-6, 6]) { const p = new T.Mesh(new T.BoxGeometry(.4, 8, .4), steel); p.position.set(x, 4, 0); g.add(p); }
    const beam = new T.Mesh(new T.BoxGeometry(12.4, .45, .45), steel); beam.position.y = 7.9; g.add(beam);
    const panel = new T.Mesh(new T.BoxGeometry(8.4, 2.1, .14), new T.MeshStandardMaterial({ color: 0x0b6e4f, roughness: .5 })); panel.position.y = 6.5; g.add(panel);
    const txt = new T.Mesh(new T.PlaneGeometry(8.4, 2.1), new T.MeshBasicMaterial({ map: signTex, transparent: true, fog: true })); txt.position.set(0, 6.5, .09); g.add(txt);
    return g;
  }
  [0, -180, -360].forEach(z => { const g = gantry(); g.position.z = z; signs.add(g); });

  /* Camión: cabina de perfil curvo, aristas redondeadas, guardabarros, ruedas dobles y reflejos */
  const truck = new T.Group(); scene.add(truck);

  // Reflejos: un cielo de atardecer pequeño que solo usa el camión (el resto de la escena no lo recibe)
  const envTex = (() => {
    const es = new T.Scene();
    const g = new T.SphereGeometry(10, 32, 20), pos = g.attributes.position, col = new Float32Array(pos.count * 3), c = new T.Color();
    const top = new T.Color('#4a5f9a'), hor = new T.Color('#ffb27a'), gnd = new T.Color('#1b1511');
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i) / 10;
      if (y >= 0) c.copy(hor).lerp(top, Math.pow(y, .6)); else c.copy(hor).lerp(gnd, Math.min(1, -y * 3));
      col.set([c.r, c.g, c.b], i * 3);
    }
    g.setAttribute('color', new T.BufferAttribute(col, 3));
    es.add(new T.Mesh(g, new T.MeshBasicMaterial({ vertexColors: true, side: T.BackSide })));
    const lamp = (w, h, x, y, z, rgb) => {   // luces suaves que dibujan los brillos largos sobre la pintura
      const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(...rgb), side: T.DoubleSide }));
      m.position.set(x, y, z); m.lookAt(0, 0, 0); es.add(m);
    };
    lamp(4, 1.2, -6, 3, -6, [7, 5, 3]); lamp(8, 1.4, 0, 8, 2, [3.5, 3.8, 4.5]); lamp(1.2, 5, 7, 2, 3, [3, 3.4, 4]);
    const pm = new T.PMREMGenerator(renderer);
    const rt = pm.fromScene(es, .03); pm.dispose();
    return rt.texture;
  })();
  const envMats = [];   // materiales con reflejo: se atenúan de noche
  const std = (color, o = {}) => {
    const { ei = 1, ...rest } = o;
    const m = new T.MeshStandardMaterial({ color, roughness: .5, metalness: .15, envMap: envTex, ...rest });
    m.userData.ei = ei; envMats.push(m); return m;
  };
  const part = (g, m, x, y, z, parent = truck) => { const o = new T.Mesh(g, m); o.position.set(x, y, z); parent.add(o); return o; };
  const bx = (w, h, d) => new T.BoxGeometry(w, h, d);

  // caja con esquinas y aristas redondeadas
  function rrShape(w, h, r) {
    const x = -w / 2, y = -h / 2, s = new T.Shape(); r = Math.min(r, w / 2 - .001, h / 2 - .001);
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r);
    s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
    s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s;
  }
  function rbox(w, h, d, r = .1, b = .04) {
    const g = new T.ExtrudeGeometry(rrShape(w, h, r), { depth: Math.max(.001, d - 2 * b), bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 2, curveSegments: 6 });
    g.translate(0, 0, -(d - 2 * b) / 2); return g;
  }
  // polígono (z, y, radio de la esquina) con esquinas curvas; en el Shape x = -z para que el frente quede hacia -z
  function polyShape(pts, r = .2) {
    const n = pts.length, s = new T.Shape(), P = pts.map(([z, y]) => new T.Vector2(-z, y));
    for (let i = 0; i < n; i++) {
      const p0 = P[(i + n - 1) % n], p1 = P[i], p2 = P[(i + 1) % n];
      const a = p1.clone().sub(p0), c = p2.clone().sub(p1), la = a.length(), lc = c.length();
      const rr = Math.min(pts[i][2] ?? r, la / 2, lc / 2);
      const s1 = p1.clone().addScaledVector(a.divideScalar(la), -rr), s2 = p1.clone().addScaledVector(c.divideScalar(lc), rr);
      if (i === 0) s.moveTo(s1.x, s1.y); else s.lineTo(s1.x, s1.y);
      s.quadraticCurveTo(p1.x, p1.y, s2.x, s2.y);
    }
    s.closePath(); return s;
  }
  // perfil lateral extruido a lo ancho (x), con el borde redondeado
  function profileGeo(pts, width, b = .12) {
    const g = new T.ExtrudeGeometry(polyShape(pts), { depth: width - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelOffset: -b, bevelSegments: 3, curveSegments: 8 });
    g.translate(0, 0, -(width - 2 * b) / 2); g.rotateY(Math.PI / 2); return g;
  }
  // guardabarros: medio anillo sobre la rueda
  function arch(r, w) {
    const s = new T.Shape(); s.absarc(0, 0, r, 0, Math.PI, false); s.lineTo(-(r - .07), 0); s.absarc(0, 0, r - .07, Math.PI, 0, true); s.closePath();
    const g = new T.ExtrudeGeometry(s, { depth: w, bevelEnabled: false, curveSegments: 20 });
    g.translate(0, 0, -w / 2); g.rotateY(Math.PI / 2); return g;
  }

  const body = new T.MeshPhysicalMaterial({ color: 0x0f7d58, roughness: .32, metalness: .35, clearcoat: 1, clearcoatRoughness: .12, envMap: envTex });
  body.userData.ei = 1.1; envMats.push(body);
  const dark = std(0x171c1f, { roughness: .7, ei: .3 });
  const chrome = std(0xdde4e1, { metalness: 1, roughness: .16, ei: 1.5 });
  const steelM = std(0x9aa7a2, { metalness: .6, roughness: .35 });
  const bumperM = std(0x262c2f, { roughness: .35, metalness: .6 });
  const glass = std(0x0a1722, { metalness: .9, roughness: .08, emissive: 0x0b2236, emissiveIntensity: .35, side: T.DoubleSide, ei: 1.6 });
  const orangeM = std(0xff5a1f, { emissive: 0xff5a1f, emissiveIntensity: .35, roughness: .4 });
  const lampM = new T.MeshStandardMaterial({ color: 0xfff4d0, emissive: 0xfff0c0, emissiveIntensity: 2.2 });
  const amberM = new T.MeshStandardMaterial({ color: 0xffa21a, emissive: 0xff8a00, emissiveIntensity: 1.4 });
  const redM = new T.MeshStandardMaterial({ color: 0xff2a1a, emissive: 0xff2a1a, emissiveIntensity: 1.8 });
  const rubber = std(0x0d1011, { roughness: .92, metalness: 0, ei: .12, side: T.DoubleSide });

  // sombra de contacto sobre el asfalto
  const shadowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, 'rgba(0,0,0,.8)'); g.addColorStop(.6, 'rgba(0,0,0,.5)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c);
  })();
  const shadow = new T.Mesh(new T.PlaneGeometry(4.4, 14.5).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  shadow.position.set(0, .075, -.1); shadow.renderOrder = 1; scene.add(shadow);

  /* Chasis: dos largueros, travesaños y quinta rueda */
  for (const s of [-1, 1]) part(bx(.22, .36, 11.6), dark, s * .55, .78, 0);
  for (const z of [-5.2, -3.2, -1.2, .8, 2.8, 4.8]) part(bx(1.3, .14, .16), dark, 0, .74, z);
  part(new T.CylinderGeometry(.62, .62, .1, 24), steelM, 0, .96, -2.2);
  for (const [x, c] of [[-.28, 0xd23a2a], [.28, 0x2a6fd2]]) {   // mangueras de aire entre cabina y trailer
    const h = part(new T.CylinderGeometry(.035, .035, .5, 8), std(c, { roughness: .6 }), x, 1.55, -3.33); h.rotation.x = Math.PI / 2;
  }

  /* Cabina */
  part(profileGeo([[-5.95, 1.05, .14], [-5.95, 2.5, .3], [-5.6, 3.5, .32], [-3.45, 3.5, .3], [-3.45, 1.05, .14]], 2.5), body, 0, 0, 0);
  // parabrisas inclinado y marco
  const rake = Math.atan2(.35, 1.0);
  const ws = part(bx(2.12, .6, .035), glass, -5.794, 3.007, 0); ws.position.z = -5.794; ws.rotation.x = rake;
  const wf = part(bx(2.24, .7, .02), dark, -5.78, 3.0, 0); wf.position.z = -5.78; wf.rotation.x = rake;
  // ventanas laterales y puertas
  const sideGlass = new T.ShapeGeometry(polyShape([[-5.45, 3.32], [-4.3, 3.32], [-4.3, 2.58], [-5.78, 2.58]], .1), 6).rotateY(Math.PI / 2);
  for (const s of [-1, 1]) {
    part(sideGlass, glass, s * 1.262, 0, 0);
    for (const z of [-5.3, -4.15]) part(bx(.02, 1.75, .03), dark, s * 1.255, 2.25, z);          // juntas de la puerta
    part(rbox(.05, .09, .3, .03, .012), chrome, s * 1.272, 2.35, -4.35);                        // manilla
    part(bx(.016, .09, 2.3), orangeM, s * 1.253, 2.12, -4.6);                                   // franja naranja
    part(rbox(.1, .7, .26, .05, .03), dark, s * 1.62, 2.95, -5.2);                              // espejo
    part(new T.CylinderGeometry(.018, .018, .38, 6).rotateZ(Math.PI / 2), dark, s * 1.43, 3.05, -5.28);
    part(rbox(.09, .22, .14, .04, .02), dark, s * 1.6, 2.45, -5.22);
  }
  // deflector aerodinámico
  part(profileGeo([[-5.25, 3.45], [-3.5, 3.45], [-3.5, 4.3], [-3.8, 4.34], [-5.2, 3.65]], 2.3, .05), orangeM, 0, 0, 0);
  for (const x of [-.8, -.4, 0, .4, .8]) part(rbox(.2, .1, .12, .04, .02), amberM, x, 3.56, -5.38);   // luces de techo

  /* Frente: parrilla, faros y parachoques */
  part(rbox(1.64, .9, .08, .12, .03), chrome, 0, 1.78, -5.945);
  part(rbox(1.48, .74, .08, .1, .03), dark, 0, 1.78, -5.965);
  for (const y of [1.55, 1.72, 1.89, 2.06]) part(rbox(1.3, .05, .06, .02, .01), chrome, 0, y, -5.995);
  for (const s of [-1, 1]) {
    part(rbox(.5, .6, .12, .14, .04), dark, s * 1.0, 1.78, -5.96);
    part(rbox(.4, .22, .07, .08, .025), lampM, s * 1.0, 1.95, -5.99);
    part(rbox(.4, .13, .07, .05, .02), amberM, s * 1.0, 1.66, -5.99);
  }
  part(rbox(2.7, .34, .55, .13, .05), bumperM, 0, .98, -6.0);
  part(rbox(1.6, .08, .3, .03, .015), chrome, 0, 1.0, -6.27);
  part(rbox(2.0, .22, .3, .08, .03), dark, 0, .72, -5.85);

  // escapes verticales detrás de la cabina, más altos que el deflector
  const STACK_X = 1.5, STACK_Z = -3.62, STACK_TOP = 4.4;
  for (const s of [-1, 1]) {
    const sx = s * STACK_X;
    part(new T.CylinderGeometry(.11, .11, STACK_TOP - 1.3, 16), chrome, sx, (STACK_TOP + 1.3) / 2, STACK_Z);
    part(new T.CylinderGeometry(.16, .16, .08, 16), dark, sx, 1.33, STACK_Z);
    for (const y of [2.0, 3.3]) {
      part(new T.CylinderGeometry(.145, .145, .09, 16), dark, sx, y, STACK_Z);
      part(bx(.3, .1, .1), dark, s * 1.38, y, STACK_Z);
    }
    part(new T.CylinderGeometry(.15, .15, .1, 16), chrome, sx, STACK_TOP - .05, STACK_Z);
    const hole = part(new T.CircleGeometry(.1, 16), new T.MeshBasicMaterial({ color: 0x050505 }), sx, STACK_TOP + .003, STACK_Z);
    hole.rotation.x = -Math.PI / 2;
    // tanque de combustible entre los ejes
    const tank = part(new T.CapsuleGeometry(.3, .35, 6, 18).rotateX(Math.PI / 2), chrome, s * 1.46, .95, -3.95);
    for (const dz of [-.22, .22]) part(new T.CylinderGeometry(.312, .312, .05, 18).rotateX(Math.PI / 2), dark, s * 1.46, .95, -3.95 + dz);
  }

  /* Trailer: la caja transparente donde se va llenando la vuelta */
  const trailer = new T.Group(); trailer.position.set(0, 0, 1.2); truck.add(trailer);
  part(rbox(2.6, .22, 8.8, .08, .03), std(0x20282b, { roughness: .6 }), 0, 1.1, 0, trailer);                     // plataforma
  for (const s of [-1, 1]) part(bx(.06, .45, 8.8), dark, s * 1.3, 1.45, 0, trailer);
  for (const s of [-1, 1]) part(bx(.05, .38, 5.2), dark, s * 1.28, .8, -.9, trailer);                             // faldón lateral
  for (const s of [-1, 1]) { part(bx(.1, .95, .1), dark, s * 1.0, .55, -2.0, trailer); part(rbox(.3, .06, .3, .05, .02), dark, s * 1.0, .09, -2.0, trailer); }   // patas de apoyo
  const wallGeo = bx(2.6, 3.0, 8.8);
  const wallMat = new T.MeshStandardMaterial({ color: 0x8fe0c0, transparent: true, opacity: .12, roughness: .2, depthWrite: false });
  part(wallGeo, wallMat, 0, 2.72, 0, trailer);
  const edgeMat = new T.LineBasicMaterial({ color: 0xff7a40, transparent: true, opacity: 1 });
  const edges = new T.LineSegments(new T.EdgesGeometry(wallGeo), edgeMat); edges.position.set(0, 2.72, 0); trailer.add(edges);
  for (const s of [-1, 1]) part(rbox(.34, .2, .08, .06, .02), redM, s * 1.0, 1.5, 4.43, trailer);                   // luces traseras
  part(rbox(2.5, .24, .2, .08, .03), bumperM, 0, .9, 4.55, trailer);                                              // parachoques trasero

  // logo en los costados
  const decalTex = (() => {
    const c = document.createElement('canvas'); c.width = 1024; c.height = 256;
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4;
    const draw = () => {
      const x = c.getContext('2d'); x.clearRect(0, 0, 1024, 256);
      x.fillStyle = '#ff5a1f'; x.fillRect(0, 196, 1024, 14);
      x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle';
      x.font = '900 118px Overpass, Arial, sans-serif'; x.fillText('VUELTA LLENA', 512, 100);
      x.font = '800 44px Overpass, Arial, sans-serif'; x.fillStyle = '#ffd5c2'; x.fillText('DESPACHADOR CON IA PARA CAMIONEROS', 512, 242);
      tex.needsUpdate = true;
    };
    draw(); document.fonts?.ready.then(draw).catch(() => {}); return tex;
  })();
  const decalMat = new T.MeshBasicMaterial({ map: decalTex, transparent: true, depthWrite: false, opacity: .95 });
  for (const s of [-1, 1]) { const d = new T.Mesh(new T.PlaneGeometry(7, 1.75), decalMat); d.position.set(s * 1.32, 2.7, 0); d.rotation.y = s * Math.PI / 2; trailer.add(d); }

  // cajas de la carga (aparecen al llenarse la vuelta)
  const crateMats = [0xff5a1f, 0xe98b4f, 0x14a274, 0xd8c7a0].map(c => std(c, { roughness: .7, metalness: 0, ei: .3 }));
  const crateGeo = rbox(1.05, .95, 1.05, .14, .05);
  const crates = [];
  for (let layer = 0; layer < 2; layer++) for (let zi = 0; zi < 7; zi++) for (let xi = 0; xi < 2; xi++) {
    const c = new T.Mesh(crateGeo, crateMats[(layer + zi * 2 + xi) % 4]);
    c.position.set(xi ? .6 : -.6, 1.75 + layer * 1.0, 3.7 - zi * 1.2);
    c.scale.setScalar(0); c.visible = false; trailer.add(c); crates.push(c);
  }

  /* Ruedas: neumático redondeado, llanta cromada, tuercas y, atrás, ruedas dobles */
  const tireGeo = new T.LatheGeometry([[.3, -.17], [.45, -.19], [.53, -.16], [.56, -.09], [.56, .09], [.53, .16], [.45, .19], [.3, .17]].map(([r, y]) => new T.Vector2(r, y)), 30).rotateZ(Math.PI / 2);
  const rimGeo = new T.CylinderGeometry(.31, .31, .3, 14).rotateZ(Math.PI / 2), discGeo = new T.CylinderGeometry(.22, .22, .34, 14).rotateZ(Math.PI / 2);
  const hubGeo = new T.CylinderGeometry(.11, .14, .42, 10).rotateZ(Math.PI / 2), nutGeo = new T.CylinderGeometry(.03, .03, .06, 6).rotateZ(Math.PI / 2);
  const barGeo = bx(.44, .1, .52);
  function addTire(g, x, s, outer) {
    part(tireGeo, rubber, x, 0, 0, g); part(rimGeo, chrome, x, 0, 0, g); part(discGeo, dark, x, 0, 0, g);
    if (!outer) return;
    part(hubGeo, chrome, x, 0, 0, g); part(barGeo, orangeM, x, 0, 0, g);
    for (let k = 0; k < 6; k++) { const a = k / 6 * Math.PI * 2; part(nutGeo, chrome, x + s * .2, Math.sin(a) * .18, Math.cos(a) * .18, g); }
  }
  const wheels = [];
  for (const z of [-4.9, -2.9, 3.7, 4.9]) for (const s of [-1, 1]) {
    const dual = z !== -4.9;
    const w = new T.Group(); w.position.set(s * 1.15, .55, z);
    addTire(w, 0, s, true);
    if (dual) addTire(w, -s * .43, s, false);
    truck.add(w); wheels.push(w);
    if (z === -4.9) part(arch(.7, .52), body, s * 1.15, .55, z);                                        // guardabarros de la cabina
    else if (z > 0) part(arch(.64, .86), dark, s * .97, .55, z);                                         // guardabarros del trailer
  }
  for (const s of [-1, 1]) part(rbox(.9, .55, .04, .05, .015), dark, s * .97, .52, 5.52);                // lodera

  // haces de luz de los focos
  const beamGeo = new T.ConeGeometry(2.6, 28, 28, 1, true).rotateX(Math.PI / 2);
  const beamMat = new T.MeshBasicMaterial({ color: 0xfff0c0, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, fog: false });
  for (const s of [-1, 1]) { const b = new T.Mesh(beamGeo, beamMat); b.position.set(s * 1.0, 1.7, -6.1 - 14); truck.add(b); }

  /* Humo de los escapes: bocanadas que suben, crecen y se quedan atrás en el aire */
  const smokeTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d');
    for (const [cx, cy, r, a] of [[64, 64, 54, .5], [50, 58, 34, .5], [78, 60, 32, .5], [62, 80, 30, .45], [64, 44, 28, .4]]) {   // nube irregular
      const g = x.createRadialGradient(cx, cy, 0, cx, cy, r);
      g.addColorStop(0, `rgba(255,255,255,${a})`); g.addColorStop(.55, `rgba(255,255,255,${a * .45})`); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    }
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
  })();
  const puffs = Array.from({ length: 190 }, () => {
    const m = new T.SpriteMaterial({ map: smokeTex, transparent: true, depthWrite: false, opacity: 0 });
    const sp = new T.Sprite(m); sp.visible = false; scene.add(sp);
    return { sp, m, age: 0, life: 1, vx: 0, vy: 0, size: 1, rot: 0, spin: 0, dens: 1, on: false };
  });
  let puffI = 0, emitAcc = 0;
  const smokeC = new T.Color();
  function emitPuff(side) {
    const p = puffs[puffI]; puffI = (puffI + 1) % puffs.length;
    p.on = true; p.age = 0; p.life = 1.9 + Math.random() * .7;
    p.vx = side * (.15 + Math.random() * .3) + (Math.random() - .5) * .3; p.vy = .9 + Math.random() * .6;
    p.size = .4 + Math.random() * .2; p.rot = Math.random() * 6.28; p.spin = (Math.random() - .5) * .8; p.dens = .75 + Math.random() * .45;
    p.sp.position.set(side * STACK_X + (Math.random() - .5) * .06, STACK_TOP + .05, STACK_Z + truck.position.z + (Math.random() - .5) * .06);
    p.sp.visible = true;
  }

  /* Mensajes del grupo: giran alrededor del camión y el agente los separa */
  function stripeTex(lines, alpha) {
    const c = document.createElement('canvas'); c.width = 256; c.height = 112;
    const x = c.getContext('2d'); x.fillStyle = `rgba(255,255,255,${alpha})`;
    lines.forEach((w, i) => { x.beginPath(); x.roundRect(10, 14 + i * 32, 236 * w, 16, 8); x.fill(); });
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
  }
  const bubbleShape = (() => {
    const w = 1.9, h = .8, r = .24, x = -w / 2, y = -h / 2, s = new T.Shape();
    s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r);
    s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
    s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s;
  })();
  const bubbleGeo = new T.ExtrudeGeometry(bubbleShape, { depth: .1, bevelEnabled: false, curveSegments: 6 }); bubbleGeo.translate(0, 0, -.05);
  const stripeGeo = new T.PlaneGeometry(1.7, .74);
  const KINDS = {
    carga: { body: new T.MeshStandardMaterial({ color: 0xff5a1f, emissive: 0xff5a1f, emissiveIntensity: .55, roughness: .5, transparent: true }), tex: stripeTex([.9, .62, .78], .9) },
    dup:   { body: new T.MeshStandardMaterial({ color: 0x4f7fb0, roughness: .6, transparent: true }), tex: stripeTex([.8, .5], .5) },
    spam:  { body: new T.MeshStandardMaterial({ color: 0x56635f, roughness: .7, transparent: true }), tex: stripeTex([.55, .85, .4], .45) },
  };
  for (const k in KINDS) KINDS[k].lines = new T.MeshBasicMaterial({ map: KINDS[k].tex, transparent: true, depthWrite: false });
  const order = Array.from({ length: 54 }, (_, i) => i).sort(() => Math.random() - .5);
  const bubbles = order.map((slot, i) => {
    const kind = i < 14 ? 'carga' : i < 28 ? 'dup' : 'spam';
    const g = new T.Group();
    g.add(new T.Mesh(bubbleGeo, KINDS[kind].body));
    const st = new T.Mesh(stripeGeo, KINDS[kind].lines); st.position.z = .07; g.add(st);
    g.visible = false; scene.add(g);
    return { g, kind, a: slot / 54 * Math.PI * 2 * 3 + Math.random() * .4, r: 3.4 + Math.random() * 6.4, y: 1.7 + Math.random() * 6.6, w: .16 + Math.random() * .1,
             ph: Math.random() * 6.28, delay: Math.random() * .6, tilt: (Math.random() - .5) * .5, j: 0, off: new T.Vector3((Math.random() - .5) * 1.6, (Math.random() - .5) * 1.2, (Math.random() - .5) * 5) };
  });
  bubbles.filter(b => b.kind === 'carga').forEach((b, j, arr) => { b.j = j / arr.length; });
  const tmpV = new T.Vector3(), tgtV = new T.Vector3(), swirlV = new T.Vector3();

  /* Estado suavizado */
  const cur = {
    cam: new T.Vector3(...S[0].cam), look: new T.Vector3(...S[0].look), speed: 1, load: 0, chat: 0, sort: 0, sr: 1,
    top: new T.Color(PAL.dusk.top), hor: new T.Color(PAL.dusk.hor), key: new T.Color(PAL.dusk.key), ki: 2.4, hi: 1, sun: 1, stars: .2, hl: .45,
  };
  const tgt = { cam: new T.Vector3(), look: new T.Vector3(), a: new T.Vector3(), b: new T.Vector3(), top: new T.Color(), hor: new T.Color(), key: new T.Color() };
  let px = 0, py = 0, W = 1, H = 1, aspect = 1, narrow = false, time = 0, dist = 0, spin = 0, last = performance.now();
  addEventListener('pointermove', e => { px = e.clientX / innerWidth - .5; py = e.clientY / innerHeight - .5; }, { passive: true });

  function resize() {
    W = innerWidth; H = innerHeight; aspect = W / H; narrow = W <= 860;
    renderer.setSize(W, H, false); camera.aspect = aspect;
  }
  addEventListener('resize', resize); resize();

  function update(dt) {
    time += dt;
    const p = progress();
    const i = Math.min(Math.floor(p), N - 2), f = p - i, t = sstep(.12, .88, f);
    const A = S[i], B = S[i + 1], PA = PAL[A.tone], PB = PAL[B.tone], k = reduce ? 6 : 3.2;

    tgt.cam.set(...A.cam).lerp(tgt.a.set(...B.cam), t);
    tgt.look.set(...A.look).lerp(tgt.b.set(...B.look), t);
    cur.cam.x = damp(cur.cam.x, tgt.cam.x, k, dt); cur.cam.y = damp(cur.cam.y, tgt.cam.y, k, dt); cur.cam.z = damp(cur.cam.z, tgt.cam.z, k, dt);
    cur.look.x = damp(cur.look.x, tgt.look.x, k, dt); cur.look.y = damp(cur.look.y, tgt.look.y, k, dt); cur.look.z = damp(cur.look.z, tgt.look.z, k, dt);
    for (const n of ['speed', 'load', 'chat', 'sort', 'sr']) cur[n] = damp(cur[n], lerp(A[n], B[n], t), k, dt);
    for (const n of ['ki', 'hi', 'sun', 'stars', 'hl']) cur[n] = damp(cur[n], lerp(PA[n], PB[n], t), k, dt);
    const kc = 1 - Math.exp(-k * dt);
    cur.top.lerp(tgt.top.copy(PA.topC).lerp(PB.topC, t), kc);
    cur.hor.lerp(tgt.hor.copy(PA.horC).lerp(PB.horC, t), kc);
    cur.key.lerp(tgt.key.copy(PA.keyC).lerp(PB.keyC, t), kc);

    // cámara (con un poco de parallax según el mouse y más distancia en pantallas angostas)
    const zoom = clamp(1.25 / aspect, 1, 1.9);
    camera.position.copy(cur.look).addScaledVector(tmpV.copy(cur.cam).sub(cur.look), zoom);
    if (!reduce) { camera.position.x += px * 1.4; camera.position.y -= py * .7; }
    camera.lookAt(cur.look);
    if (narrow) camera.setViewOffset(W, H, 0, cur.sr * H * .16, W, H);
    else camera.setViewOffset(W, H, -cur.sr * W * .17, 0, W, H);

    // cielo y luces
    skyMat.uniforms.top.value.copy(cur.top); skyMat.uniforms.hor.value.copy(cur.hor);
    scene.fog.color.copy(cur.hor); renderer.setClearColor(cur.hor);
    ridgeMatA.color.copy(cur.hor).lerp(tgt.top.set(0x0a1018), .5);
    ridgeMatB.color.copy(cur.hor).lerp(tgt.top.set(0x070d12), .72);
    sky.position.copy(camera.position);
    stars.material.opacity = cur.stars; stars.position.copy(camera.position);
    sun.material.opacity = cur.sun;
    hemi.color.copy(cur.hor).lerp(tgt.top.set(0xffffff), .25); hemi.intensity = cur.hi * 1.5; fill.intensity = .5 + cur.hi * 1.1;
    key.color.copy(cur.key); key.intensity = cur.ki;
    head.intensity = 700 * cur.hl; beamMat.opacity = .075 * cur.hl + .012;
    terrainMat.color.set(0xffffff).lerp(nightTint, clamp((cur.hl - .6) / .4));
    const envK = lerp(1, .22, clamp((cur.hl - .3) / .7));
    for (const m of envMats) m.envMapIntensity = m.userData.ei * envK;   // de noche las montañas se enfrían

    // mundo que pasa
    const v = 22 * cur.speed * (reduce ? .2 : 1);
    dist += v * dt; spin += v * dt / .55;
    const tz = dist % TL;
    tiles.forEach(({ m, j }) => { m.position.z = tz + j * TL; });
    dashes.position.z = dist % 9; posts.position.z = dist % 18; signs.position.z = dist % 180;

    // camión
    wheels.forEach(w => { w.rotation.x = -spin; });
    const bob = reduce ? 0 : Math.min(1, cur.speed);
    truck.position.y = Math.sin(time * 11) * .012 * bob;
    truck.rotation.z = Math.sin(time * .8) * .006 * bob;
    trailer.rotation.y = Math.sin(time * .6) * .004 * bob;
    const nC = crates.length;
    crates.forEach((c, n) => {
      const s = sstep(n / nC * .8, n / nC * .8 + .22, cur.load);
      const e = s < 1 ? 1 + 1.6 * Math.pow(s - 1, 3) + .6 * Math.pow(s - 1, 2) : 1;   // sobrepasa un poco y asienta
      c.scale.setScalar(Math.max(0.0001, s * e)); c.visible = s > .01;
    });
    edgeMat.opacity = lerp(.55 + .45 * Math.sin(time * 2.4) * Math.sin(time * 2.4), .38, cur.load);
    wallMat.opacity = lerp(.12, .05, cur.load);

    // humo: más denso cuando el camión va cargado y acelera
    emitAcc += (reduce ? 8 : 13) * (.55 + .45 * Math.min(1.3, cur.speed)) * (1 + .7 * cur.load) * dt;
    while (emitAcc >= 1) { emitAcc -= 1; emitPuff(-1); emitPuff(1); }
    for (const p of puffs) {
      if (!p.on) continue;
      p.age += dt;
      const k = p.age / p.life;
      if (k >= 1) { p.on = false; p.sp.visible = false; continue; }
      // en el aire quieto el humo se frena y el camión lo deja atrás: respecto del camión se va hacia +z
      p.sp.position.z += v * (1 - Math.exp(-p.age * 1.8)) * dt;
      p.sp.position.y += (1.1 * Math.exp(-p.age * .7) * p.vy + .08) * dt;
      p.sp.position.x += p.vx * dt * (1 - k * .5);
      const sz = lerp(.45, 3.6, Math.sqrt(k)) * (.85 + .15 * p.dens);
      p.sp.scale.set(sz, sz, 1);
      p.m.rotation = p.rot + p.spin * p.age;
      const g = lerp(.12, .42, Math.sqrt(k)) * lerp(1, .6, cur.hl);   // negro al salir, gris al disiparse; de noche más apagado
      p.m.color.copy(smokeC.setRGB(g, g, g).lerp(cur.hor, .12));
      const near = sstep(2.5, 8, p.sp.position.distanceTo(camera.position));   // si pasa pegado a la cámara se desvanece
      p.m.opacity = .85 * p.dens * sstep(0, .06, k) * (1 - sstep(.4, 1, k)) * near;
    }

    // mensajes
    const open = cur.chat > .01 || cur.sort > .01;
    KINDS.dup.body.opacity = KINDS.spam.body.opacity = 1 - sstep(0, .5, cur.sort);
    KINDS.dup.lines.opacity = KINDS.spam.lines.opacity = KINDS.dup.body.opacity;
    for (const b of bubbles) {
      const grow = sstep(b.delay, b.delay + .4, cur.chat);
      let s = grow;
      const ang = b.a + b.w * time;
      swirlV.set(Math.cos(ang) * b.r * 1.25, b.y + Math.sin(time * .7 + b.ph) * .3, -2 + Math.sin(ang) * b.r * .9);
      if (b.kind === 'carga') {
        const q = clamp((cur.sort * 1.5 - b.j * .55) / .8), e = q * q * (3 - 2 * q);
        tgtV.set(0, 2.9, 1.2).add(b.off); tgtV.y += Math.sin(Math.PI * e) * 2.4;
        tmpV.lerpVectors(swirlV, tgtV, e); s *= 1 - sstep(.75, 1, q) + 0.0001; s *= lerp(1, .45, e);
        b.g.position.copy(tmpV);
      } else {
        tmpV.copy(swirlV); tmpV.y += cur.sort * 3; tmpV.x *= 1 + cur.sort * .35; s *= lerp(1, .6, cur.sort);
        b.g.position.copy(tmpV);
      }
      b.g.visible = open && s > .015; b.g.scale.setScalar(Math.max(s * .85, .0001));
      b.g.quaternion.copy(camera.quaternion); b.g.rotateZ(b.tilt);
    }
  }

  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(.05, (now - last) / 1000); last = now;
    update(dt);
    renderer.render(scene, camera);
  }
  requestAnimationFrame(frame);
  document.body.classList.add('gl-ready');
  window.__vl = { scene, camera, renderer, settle: (n = 150) => { for (let i = 0; i < n; i++) update(.05); } };   // depuración desde la consola
}
