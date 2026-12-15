import {api, append, byId, link, rub, run} from './api.js';

function showDecision(result) {
  const box = byId('verdict');
  box.replaceChildren();
  box.hidden = false;
  box.classList.toggle('bad', !result.approved);
  append(box, 'h3', result.approved ? 'Выплата одобрена' : 'Отказ в выплате');
  append(box, 'div', rub(result.amount), 'amount');
  append(box, 'p', result.analysis_source === 'gigachat'
    ? 'Анализ GigaChat · расчёт по полису'
    : 'Расчёт по полису без анализа заявления GigaChat', 'subtle');
  if (result.explanation) append(box, 'p', result.explanation);
  for (const item of result.citations) {
    append(box, 'blockquote', 'Пункт ' + item.clause + '. «' + item.text + '»');
  }
  if (result.image_analysis) {
    const details = document.createElement('details');
    append(details, 'summary', result.image_analysis.source === 'gigachat' ? 'Что увидел GigaChat на фото' : 'Фото не анализировалось');
    append(details, 'p', result.image_analysis.description);
    box.append(details);
  }
  link(box, 'Оценить объяснение', '/ui/profile.html?event=' + result.id);
}

const description = byId('description');
const descriptionCount = byId('descriptionCount');

function updateDescription() {
  const text = description.value;
  descriptionCount.textContent = text.length + ' / ' + description.maxLength;
  description.setCustomValidity(text && !text.trim() ? 'Опишите, что произошло.' : '');
  if (!CSS.supports('field-sizing', 'content')) {
    description.style.height = 'auto';
    const borders = description.offsetHeight - description.clientHeight;
    description.style.height = (description.scrollHeight + borders) + 'px';
  }
}

description.addEventListener('input', updateDescription);
window.addEventListener('pageshow', updateDescription);
window.addEventListener('resize', updateDescription);
updateDescription();

run(async () => {
  const options = await api('/options');
  if (!Array.isArray(options.products)) {
    throw new Error('Сервер использует прежнюю версию формы. Перезапустите приложение и обновите страницу.');
  }
  const params = new URLSearchParams(location.search);
  const products = new Map(options.products.map(product => [product.id, product]));
  byId('policy').value = params.get('policy') || '';
  const key = new URLSearchParams(location.hash.slice(1)).get('key');
  const policyInput = byId('policy');
  const eventInput = byId('event');
  const productInput = byId('product');
  for (const product of products.values()) productInput.add(new Option(product.name, product.id));
  productInput.value = products.has(params.get('product')) ? params.get('product') : '';

  function showEvents(events) {
    const photoLabels = {
      concert: 'Фото афиши концерта',
      train: 'Фото объявления о рейсе или расписания поездов',
      'train-seat': 'Фото объявления о рейсе или расписания поездов',
    };
    byId('photoLabel').textContent = photoLabels[productInput.value] || 'Фото застрахованного товара';
    eventInput.replaceChildren(new Option('Выберите вид события', ''));
    for (const [code, label] of Object.entries(events)) eventInput.add(new Option(label, code));
    byId('verdict').hidden = true;
  }
  function showProductEvents() {
    showEvents(products.get(productInput.value)?.events ?? {});
  }
  productInput.addEventListener('change', () => {
    policyInput.value = '';
    policyInput.setCustomValidity('');
    byId('status').textContent = 'Введите номер полиса для выбранного товара.';
    showProductEvents();
  });

  async function loadEvents() {
    const id = policyInput.value.trim();
    byId('status').textContent = '';
    showProductEvents();
    policyInput.setCustomValidity(id ? 'Введите действительный номер полиса.' : '');
    if (!/^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(id)) return;
    try {
      const policy = await api('/policy/' + id + '/events?include_product=true', 'GET', undefined,
        key ? {'X-Claim-Key': key} : {});
      if (policyInput.value.trim() !== id) return;
      if (!policy.product || !policy.events) {
        throw new Error('Не удалось загрузить данные полиса. Перезапустите приложение и обновите страницу.');
      }
      if (!Array.from(productInput.options).some(option => option.value === policy.product)) {
        productInput.add(new Option(policy.name, policy.product));
      }
      productInput.value = policy.product;
      showEvents(policy.events);
      policyInput.setCustomValidity('');
    } catch (error) {
      if (policyInput.value.trim() === id) byId('status').textContent = error.message;
    }
  }
  policyInput.addEventListener('input', loadEvents);
  await loadEvents();
  byId('day').value = byId('day').max = options.today;
  const file = byId('photo');
  const preview = byId('photoPreview');
  const form = byId('claim');
  const errorBox = byId('claimError');
  form.addEventListener('input', () => {
    byId('verdict').hidden = true;
    errorBox.hidden = true;
  });
  let previewUrl = '';
  file.addEventListener('change', () => {
    file.setCustomValidity(file.files[0]?.size > 5 * 1024 * 1024 ? 'Выберите фото до 5 МБ.' : '');
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    const chosen = file.files[0];
    preview.hidden = !chosen;
    if (chosen) {
      previewUrl = URL.createObjectURL(chosen);
      preview.src = previewUrl;
    } else {
      previewUrl = '';
      preview.removeAttribute('src');
    }
  });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const progress = byId('progress');
    if (!progress.hidden) return;
    byId('verdict').hidden = true;
    byId('status').textContent = '';
    errorBox.hidden = true;
    const body = new FormData(form);
    if (key) body.set('qr_key', key);
    const controls = Array.from(form.elements).filter(control => !control.disabled);
    for (const control of controls) control.disabled = true;
    progress.textContent = 'GigaChat сверяет фото с товаром в полисе и проверяет заявление…';
    progress.hidden = false;
    try {
      showDecision(await api('/events/claim', 'POST', body));
      byId('verdict').scrollIntoView({block: 'nearest'});
    } catch (error) {
      errorBox.textContent = error.message;
      errorBox.hidden = false;
      errorBox.scrollIntoView({block: 'nearest'});
    } finally {
      progress.hidden = true;
      for (const control of controls) control.disabled = false;
    }
  });
});
