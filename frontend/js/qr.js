import {append} from './api.js';

export function renderQr(parent, url) {
  const panel = append(parent, 'details', '', 'qr-panel');
  panel.open = true;
  append(panel, 'summary', 'QR-код полиса');
  const image = append(panel, 'img', '');
  image.src = url;
  image.alt = 'QR-код для подачи страхового события';
  image.width = 224;
  image.height = 224;
  append(panel, 'p', 'Сканируйте код, чтобы открыть форму с номером полиса.');
}
