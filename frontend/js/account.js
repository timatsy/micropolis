import {api} from './api.js';

const nav = document.querySelector('header nav');
if (nav) setupAccount(nav);

function setupAccount(nav) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'account-trigger';
  button.textContent = 'Регистрация';
  button.setAttribute('aria-haspopup', 'dialog');
  const accountControl = document.createElement('div');
  accountControl.className = 'account-control';
  const menu = document.createElement('div');
  menu.id = 'account-menu';
  menu.className = 'account-menu';
  menu.hidden = true;
  menu.innerHTML = '<a href="/ui/profile.html">Профиль</a><button type="button" class="account-exit">Выйти</button>';
  accountControl.append(button, menu);
  nav.append(accountControl);

  const dialog = document.createElement('dialog');
  dialog.className = 'account-dialog';
  dialog.setAttribute('aria-labelledby', 'account-title');
  dialog.innerHTML = `
    <div class="account-header">
      <h2 id="account-title">Регистрация</h2>
      <button type="button" class="secondary account-close" aria-label="Закрыть">×</button>
    </div>
    <form class="account-form">
      <div class="account-name-field">
        <label for="account-name">Имя</label>
        <input id="account-name" name="name" autocomplete="name" required maxlength="60">
      </div>
      <label for="account-email">Email</label>
      <input id="account-email" name="email" type="email" autocomplete="email" required maxlength="254">
      <label for="account-password">Пароль</label>
      <input id="account-password" name="password" type="password" autocomplete="new-password" required minlength="8" maxlength="128" aria-describedby="account-hint">
      <p class="subtle" id="account-hint">Минимум 8 символов.</p>
      <div class="actions">
        <button type="submit">Зарегистрироваться</button>
        <button type="button" class="secondary account-switch">Уже есть аккаунт? Войти</button>
      </div>
    </form>
    <p class="account-status" role="status" aria-live="polite"></p>`;
  document.body.append(dialog);

  const form = dialog.querySelector('form');
  const title = dialog.querySelector('h2');
  const nameField = dialog.querySelector('.account-name-field');
  const status = dialog.querySelector('.account-status');
  const submit = form.querySelector('button[type="submit"]');
  const switchMode = dialog.querySelector('.account-switch');
  const exit = menu.querySelector('.account-exit');
  const pageStatus = document.getElementById('status');
  let registering = true;
  let account = null;

  function render() {
    button.textContent = account ? 'Аккаунт' : 'Регистрация';
    title.textContent = registering ? 'Регистрация' : 'Вход';
    if (account) {
      button.removeAttribute('aria-haspopup');
      button.setAttribute('aria-controls', menu.id);
      button.setAttribute('aria-expanded', String(!menu.hidden));
    } else {
      button.setAttribute('aria-haspopup', 'dialog');
      button.removeAttribute('aria-controls');
      button.removeAttribute('aria-expanded');
      menu.hidden = true;
    }
    form.hidden = Boolean(account);
    nameField.hidden = !registering;
    form.elements.name.required = registering;
    form.elements.name.disabled = !registering;
    form.elements.password.autocomplete = registering ? 'new-password' : 'current-password';
    submit.textContent = registering ? 'Зарегистрироваться' : 'Войти';
    switchMode.textContent = registering ? 'Уже есть аккаунт? Войти' : 'Создать аккаунт';
  }

  function showMenu(open) {
    menu.hidden = !open;
    button.setAttribute('aria-expanded', String(open));
  }

  button.addEventListener('click', () => {
    if (account) {
      showMenu(menu.hidden);
      return;
    }
    status.textContent = '';
    status.classList.remove('error');
    render();
    dialog.showModal();
    (registering ? form.elements.name : form.elements.email).focus();
  });
  document.addEventListener('click', event => {
    if (!menu.hidden && !accountControl.contains(event.target)) showMenu(false);
  });
  accountControl.addEventListener('focusout', event => {
    if (!menu.hidden && !accountControl.contains(event.relatedTarget)) showMenu(false);
  });
  accountControl.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !menu.hidden) {
      event.preventDefault();
      showMenu(false);
      button.focus();
    }
  });
  dialog.querySelector('.account-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    form.elements.password.value = '';
    button.focus();
  });
  switchMode.addEventListener('click', () => {
    registering = !registering;
    status.textContent = '';
    form.elements.password.value = '';
    render();
    (registering ? form.elements.name : form.elements.email).focus();
  });

  async function submitAction(control, action, message = status) {
    message.textContent = '';
    message.classList.remove('error');
    control.disabled = true;
    try {
      await action();
    } catch (error) {
      message.textContent = error.message;
      message.classList.add('error');
    } finally {
      control.disabled = false;
    }
  }

  form.addEventListener('submit', event => {
    event.preventDefault();
    const isRegistration = registering;
    const values = Object.fromEntries(new FormData(form));
    submitAction(submit, async () => {
      const result = await api('/auth/' + (isRegistration ? 'register' : 'login'), 'POST', values);
      account = result.account;
      form.reset();
      if (isRegistration) {
        render();
        status.textContent = 'Регистрация завершена.';
        if (dialog.open) dialog.querySelector('.account-close').focus();
        document.dispatchEvent(new CustomEvent('micropolis:account-changed', {detail: account}));
      } else {
        location.reload();
      }
    });
  });
  exit.addEventListener('click', () => submitAction(exit, async () => {
    await api('/auth/logout', 'POST');
    location.reload();
  }, pageStatus));
  api('/auth/me').then(result => {
    if (account) return;
    account = result.account;
    render();
  }).catch(() => {});
}
