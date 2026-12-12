export const byId = id => document.getElementById(id);
export const rub = amount => new Intl.NumberFormat('ru-RU').format(amount) + ' ₽';

export function append(parent, tag, content, className) {
  const node = document.createElement(tag);
  node.textContent = content;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

export async function api(url, method = 'GET', body, headers = {}) {
  const options = {method, headers};
  if (body instanceof FormData) {
    options.body = body;
  } else if (body !== undefined) {
    options.headers = {...headers, 'Content-Type': 'application/json'};
    options.body = JSON.stringify(body);
  }
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Проверьте поля формы.');
  return data;
}

export function link(parent, text, href) {
  const anchor = append(parent, 'a', text);
  anchor.href = href;
  return anchor;
}

export async function run(action, button) {
  const status = byId('status');
  status.textContent = '';
  if (button) button.disabled = true;
  try {
    await action();
  } catch (error) {
    status.textContent = error.message;
  } finally {
    if (button) button.disabled = false;
  }
}
