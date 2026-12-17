import {api, append, byId, link, run} from './api.js';
import {renderQr} from './qr.js?v=2';

run(async () => {
  const policies = await api('/policies');
  const items = byId('items');
  const empty = byId('policy-empty');
  if (!policies.length) {
    empty.textContent = 'У вас пока нет полисов.';
    empty.hidden = false;
    link(items, 'Перейти в корзину', '/ui/cart.html');
    return;
  }
  const cards = policies.map(policy => {
    const article = append(items, 'article', '', 'wrap');
    const info = append(article, 'div', '', 'policy-info');
    append(info, 'h2', policy.name);
    append(info, 'p', policy.id, 'subtle');
    const dateLabel = day => day.split('-').reverse().join('.');
    append(info, 'p', dateLabel(policy.start) + ' — ' + dateLabel(policy.end));
    append(info, 'p', policy.paid ? 'Выплата одобрена' : 'Без выплаты',
           policy.paid ? 'policy-state paid' : 'policy-state');
    const actions = append(info, 'div', '', 'actions');
    link(actions, 'Скачать полис DOCX', policy.docx_url);
    const claim = new URLSearchParams({policy: policy.id, product: policy.product});
    link(actions, 'Проверить событие', '/claim?' + claim);
    renderQr(article, policy.qr_url);
    return {article, status: policy.paid ? 'paid' : 'unpaid'};
  });

  const filter = byId('policy-filter');
  const buttons = filter.querySelectorAll('button');
  for (const button of buttons) {
    const value = button.dataset.filter;
    const matches = card => value === 'all' || card.status === value;
    const count = cards.filter(matches).length;
    append(button, 'span', count, 'policy-count');
    button.addEventListener('click', () => {
      for (const option of buttons) option.setAttribute('aria-pressed', String(option === button));
      for (const card of cards) card.article.hidden = !matches(card);
      empty.hidden = count > 0;
      empty.textContent = value === 'paid' ? 'Оплаченных полисов пока нет.' : 'Неоплаченных полисов пока нет.';
    });
  }
  filter.hidden = false;
});
