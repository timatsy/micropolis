import {api, append, byId, rub, run} from './api.js';

function showAccount(account) {
  byId('profile-identity').textContent = account?.name ?? 'Гость';
  byId('profile-email').textContent = account?.email ?? 'Статистика текущего браузера.';
}

function showStats(data) {
  const panel = byId('profile-stats');
  panel.replaceChildren();
  const stats = [
    ['Полисы', data.policies],
    ['Обращения', data.events],
    ['Одобренные выплаты', data.payouts],
    ['Отказы', data.denials],
    ['Сумма выплат', rub(data.payout_total)],
    ['Оставленные оценки', data.feedback_count],
  ];
  for (const [label, value] of stats) {
    const item = append(panel, 'div', '', 'profile-stat');
    append(item, 'dt', label);
    append(item, 'dd', value);
  }
}

document.addEventListener('micropolis:account-changed', event => showAccount(event.detail));

run(async () => {
  const [profile, stats] = await Promise.all([api('/auth/me'), api('/metrics/profile')]);
  showAccount(profile.account);
  showStats(stats);

  const eventId = new URLSearchParams(location.search).get('event');
  if (!eventId) return;
  await api('/events/' + encodeURIComponent(eventId));
  byId('profile-feedback').hidden = false;
  byId('feedback').addEventListener('submit', event => {
    event.preventDefault();
    run(async () => {
      const verdict = byId('verdictCorrect').value;
      await api('/metrics', 'POST', {
        event_id: eventId, understood: byId('understood').value === 'yes',
        verdict_correct: verdict ? verdict === 'yes' : null,
        score: byId('score').valueAsNumber, feedback: byId('feedbackText').value,
      });
      byId('saved').textContent = 'Оценка сохранена.';
      showStats(await api('/metrics/profile'));
    }, event.submitter);
  });
});
