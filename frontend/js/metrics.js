import {api, append, byId, run} from './api.js';

function showMetrics(data) {
  const panel = byId('metrics');
  panel.replaceChildren();
  append(panel, 'p', 'События: ' + data.events);
  append(panel, 'p', 'Одобренные выплаты: ' + data.payouts);
  append(panel, 'p', 'Отказы без цитаты: ' + data.denials_without_citation);
  append(panel, 'p', 'Оценки: ' + data.feedback_count);
  append(panel, 'p', 'Понятность по самооценкам: ' + (data.understanding_percent ?? 'пока нет данных')
    + (data.understanding_percent === null ? '' : '%'));
  append(panel, 'p', 'Средняя оценка: ' + (data.average_score ?? 'пока нет данных'));
  append(panel, 'p', 'Вердикты по пользовательским оценкам: ' + (data.verdict_accuracy === null
    ? 'пока нет данных' : data.verdict_accuracy + '% из ' + data.verdict_assessments + ' оценок'));
}

run(async () => {
  showMetrics(await api('/metrics'));
  const eventId = new URLSearchParams(location.search).get('event');
  if (!eventId) return;
  await api('/events/' + encodeURIComponent(eventId));
  byId('feedback').hidden = false;
  byId('feedback').addEventListener('submit', event => {
    event.preventDefault();
    run(async () => {
      const verdict = byId('verdictCorrect').value;
      showMetrics(await api('/metrics', 'POST', {
        event_id: eventId, understood: byId('understood').value === 'yes',
        verdict_correct: verdict ? verdict === 'yes' : null,
        score: byId('score').valueAsNumber, feedback: byId('feedbackText').value
      }));
      byId('saved').textContent = 'Оценка сохранена.';
    }, event.submitter);
  });
});
