import {api, append, byId, link, rub, run} from './api.js';

const page = document.body.dataset.page;
const items = byId('items');
const pending = new Map();

function questionForm(article, product) {
  const details = append(article, 'details', '');
  append(details, 'summary', 'Вопрос о покрытии');
  const form = append(details, 'form', '');
  const input = append(form, 'input', '');
  input.setAttribute('aria-label', 'Вопрос о покрытии');
  input.required = true;
  input.maxLength = 300;
  input.placeholder = 'Например, покрывает ли полис кражу?';
  const actions = append(form, 'div', '', 'actions');
  append(actions, 'button', 'Получить ответ', 'secondary');
  const answer = append(form, 'p', '');
  answer.setAttribute('role', 'status');
  form.addEventListener('submit', event => {
    event.preventDefault();
    run(async () => {
      const result = await api('/products/' + product.id + '/explain', 'POST', {question: input.value});
      answer.textContent = result.answer + ' (' + result.source + ')';
    }, event.submitter);
  });
}

function renderProducts(products) {
  items.replaceChildren();
  if (!products.length) {
    link(items, 'Выбрать товар в каталоге', '/');
    return;
  }
  for (const product of products) {
    const article = append(items, 'article', '');
    append(article, 'h2', product.name);
    if (page === 'catalog') {
      article.dataset.product = product.id;
      const art = append(article, 'div', '', 'product-art');
      const image = append(art, 'img', '');
      image.alt = '';
      image.src = '/ui/catalog/' + encodeURIComponent(product.id) + '.svg';
      const amount = append(article, 'p', '', 'amount');
      append(amount, 'strong', rub(product.price));
      append(amount, 'span', 'полис ' + rub(product.premium), 'premium');
      const actions = append(article, 'div', '', 'actions');
      const button = append(actions, 'button', 'Добавить в корзину');
      button.addEventListener('click', () => run(async () => {
        await api('/cart', 'POST', {product_id: product.id});
        location.href = '/ui/cart.html';
      }, button));
      continue;
    }
    append(article, 'p', 'Товар ' + rub(product.price) + ' · полис ' + rub(product.premium), 'amount');
    const card = append(article, 'div', '', 'offer');
    append(card, 'h3', 'Микрополис на 30 дней');
    const explanation = append(card, 'ol', '');
    product.explanation.forEach(line => append(explanation, 'li', line));
    const total = append(article, 'p', 'Всего с полисом ', 'total');
    append(total, 'strong', rub(product.price + product.premium));
    const actions = append(article, 'div', '', 'actions');
    const checkout = append(actions, 'button', 'Оформить с полисом');
    checkout.addEventListener('click', () => run(async () => {
      if (!pending.has(product.id)) pending.set(product.id, crypto.randomUUID());
      await api('/checkout', 'POST', {product_id: product.id, request_id: pending.get(product.id)});
      location.href = '/ui/checkout.html';
    }, checkout));
    const remove = append(actions, 'button', 'Удалить', 'secondary');
    remove.addEventListener('click', () => run(async () => {
      renderProducts(await api('/cart/' + product.id, 'DELETE'));
    }, remove));
    questionForm(article, product);
  }
}

run(async () => {
  renderProducts(await api(page === 'catalog' ? '/products' : '/cart'));
});
