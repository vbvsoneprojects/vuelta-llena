// Recorrido ilustrativo: nunca usa el micrófono ni llama al agente real.
const el = id => document.getElementById(id);
const stages = [
  { status: 'Tu asistente está listo', orb: 'Toca para comenzar', line: '“Estoy libre en Santiago y vuelvo a San Antonio.”', next: 'Ver cómo responde', caption: 'Pedro abre el botón que recibió por Telegram.', job: -1 },
  { status: 'Pedro habla', orb: 'Un mensaje basta', line: '“Estoy libre en Santiago a las tres. Quiero una carga para volver a San Antonio.”', next: 'Buscar mi regreso', caption: 'El chofer dice dónde está, cuándo queda libre y adónde regresa.', job: 0 },
  { status: 'El asistente evalúa', orb: 'Buscando', line: '“Encontré una carga en tu ruta. Descarté otra: pesa más de lo que soporta tu camión.”', next: '¿Cuánto me queda?', caption: 'El sistema revisa la capacidad y la ruta antes de ofrecer la carga.', job: 1 },
  { status: 'El asistente calcula', orb: 'Calculando', line: '“En este ejemplo, el flete paga 300 mil y los costos estimados son 180 mil. El margen estimado es 120 mil.”', next: 'Revisar propuesta', caption: 'Precio menos costos: Pedro entiende cuánto podría quedarle.', job: 2 },
  { status: 'Tú decides', orb: '¿Confirmo?', line: '“La propuesta respeta tu mínimo. Revisa las condiciones de retiro, entrega y pago. ¿Confirmo?”', next: 'Sí, confirmar ejemplo', caption: 'La negociación tiene límites. La decisión final sigue siendo del chofer.', job: 3 },
  { status: 'Ejemplo confirmado', orb: '✓', line: '“Listo, Pedro. Acuerdo registrado en este ejemplo. El cobro se verifica por separado.”', next: 'Volver a empezar', caption: 'Así se siente el recorrido. Para probar voz y respuestas reales, abre tu botón personal.', job: 3 }
];
let index = 0;
const synth = window.speechSynthesis;
function showConversation(show) {
  el('registration-copy').hidden = show;
  el('registration-preview').hidden = show;
  el('conversation-copy').hidden = !show;
  el('phone').hidden = !show;
  el('show-conversation').classList.toggle('active', show);
  el('show-onboarding').classList.toggle('active', !show);
  el('show-conversation').setAttribute('aria-pressed', String(show));
  el('show-onboarding').setAttribute('aria-pressed', String(!show));
  synth?.cancel();
}
el('show-conversation').addEventListener('click', () => showConversation(true));
el('receive-button').addEventListener('click', () => showConversation(true));
el('show-onboarding').addEventListener('click', () => showConversation(false));
function render(narrate = false) {
  const s = stages[index];
  el('voice-status').textContent = s.status;
  el('orb-label').textContent = s.orb;
  el('voice-line').textContent = s.line;
  el('voice-next').textContent = s.next;
  el('demo-caption').textContent = s.caption;
  el('offer-summary').hidden = index < 3;
  el('voice-no').hidden = index !== 4;
  el('voice-orb').dataset.stage = index;
  el('voice-orb').setAttribute('aria-label', s.next);
  document.querySelectorAll('[data-job]').forEach(node => {
    node.classList.toggle('active', Number(node.dataset.job) === s.job);
    node.classList.toggle('done', Number(node.dataset.job) < s.job);
  });
  synth?.cancel();
  if (narrate && el('voice-audio').checked && synth) {
    const speech = new SpeechSynthesisUtterance(s.line);
    speech.lang = 'es-CL'; speech.rate = 1;
    speech.onerror = () => { el('voice-audio').checked = false; };
    synth.speak(speech);
  }
}
function advance() { index = (index + 1) % stages.length; render(true); }
el('voice-next').addEventListener('click', advance);
el('voice-orb').addEventListener('click', advance);
el('voice-no').addEventListener('click', () => {
  index = 1; render();
  el('voice-line').textContent = '“De acuerdo. No confirmo esta carga. Seguimos buscando otras opciones para tu regreso.”';
});
el('replay-demo').addEventListener('click', () => { index = 0; render(); });
el('voice-audio').disabled = !synth;
el('voice-audio').addEventListener('change', () => render(true));
new IntersectionObserver(entries => {
  if (!entries[0].isIntersecting) synth?.cancel();
}).observe(el('phone'));
document.addEventListener('visibilitychange', () => { if (document.hidden) synth?.cancel(); });
window.addEventListener('pagehide', () => synth?.cancel());
render();
