import {api, append, byId, link, run} from './api.js';
import {renderQr} from './qr.js';

run(async () => {
  const policies = await api('/policies');
  const items = byId('items');
  if (!policies.length) {
    link(items, 'Перейти в корзину', '/ui/cart.html');
    return;
  }
  for (const policy of policies) {
    const article = append(items, 'article', '', 'wrap');
    const info = append(article, 'div', '', 'policy-info');
    append(info, 'h2', policy.name);
    append(info, 'p', policy.id, 'subtle');
    const dateLabel = day => day.split('-').reverse().join('.');
    append(info, 'p', dateLabel(policy.start) + ' — ' + dateLabel(policy.end));
    if (policy.paid) append(info, 'p', 'Выплата уже одобрена.');
    const actions = append(info, 'div', '', 'actions');
    link(actions, 'Скачать полис DOCX', policy.docx_url);
    const claim = new URLSearchParams({policy: policy.id, product: policy.product});
    link(actions, 'Проверить событие', '/claim?' + claim);
    renderQr(article, policy.qr_url);
  }
});
