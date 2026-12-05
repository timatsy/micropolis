import {api, append, byId, link, rub, run} from './api.js';

function showDecision(result) {
  const box = byId('verdict');
  box.replaceChildren();
  box.hidden = false;
  box.classList.toggle('bad', !result.approved);
  append(box, 'h3', result.approved ? 'Выплата одобрена' : 'Отказ в выплате');
  append(box, 'div', rub(result.amount), 'amount');
  if (result.explanation) append(box, 'p', result.explanation);
  for (const item of result.citations) {
    append(box, 'blockquote', 'Пункт ' + item.clause + '. «' + item.text + '»');
  }
  if (result.image_analysis) {
    append(box, 'h3', result.image_analysis.source === 'gigachat' ? 'Описание GigaChat' : 'Фото в деморежиме');
    append(box, 'p', result.image_analysis.description);
  }
  link(box, 'Оценить объяснение', '/ui/metrics.html?event=' + result.id);
}

run(async () => {
  const options = await api('/options');
  byId('policy').value = new URLSearchParams(location.search).get('policy') || '';
  const key = new URLSearchParams(location.hash.slice(1)).get('key');
  for (const [code, label] of Object.entries(options.events)) byId('event').add(new Option(label, code));
  byId('day').value = byId('day').max = options.today;
  const file = byId('photo');
  const preview = byId('photoPreview');
  let previewUrl = '';
  file.addEventListener('change', () => {
    file.setCustomValidity(file.files[0]?.size > 5 * 1024 * 1024 ? 'Выберите фото до 5 МБ.' : '');
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    const chosen = file.files[0];
    byId('visionOptions').hidden = !chosen || !options.vision_enabled;
    if (!chosen) byId('visionConsent').checked = false;
    preview.hidden = !chosen;
    if (chosen) {
      previewUrl = URL.createObjectURL(chosen);
      preview.src = previewUrl;
    } else {
      previewUrl = '';
      preview.removeAttribute('src');
    }
  });
  byId('claim').addEventListener('submit', event => {
    event.preventDefault();
    byId('verdict').hidden = true;
    run(async () => {
      const body = new FormData(event.currentTarget);
      if (key) body.set('qr_key', key);
      if (!file.files.length) body.delete('photo');
      showDecision(await api('/events/claim', 'POST', body));
    }, event.submitter);
  });
});
