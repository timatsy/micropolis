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
    append(article, 'h2', policy.name);
    append(article, 'p', policy.id);
    append(article, 'p', policy.start + ' — ' + policy.end);
    if (policy.paid) append(article, 'p', 'Выплата уже одобрена.');
    const actions = append(article, 'div', '', 'actions');
    link(actions, 'Скачать полис DOCX', policy.docx_url);
    const claim = new URLSearchParams({policy: policy.id, product: policy.product});
    link(actions, 'Проверить событие', '/claim?' + claim);
    renderQr(article, policy.qr_url);
  }
});
