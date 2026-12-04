import {api, operation} from './api.js';
import {element, status} from './inspect.js';

export function history(ids) {
    const panel = element('history');
    panel.replaceChildren();
    if (!ids.length) return;
    panel.append('历史交接');
    for (const id of ids) {
        const link = document.createElement('a');
        link.href = `/api/masters/${id}`;
        link.textContent = id.slice(0, 12);
        link.className = 'button mono';
        panel.append(link);
    }
}

export async function master(revision, interval) {
    const result = await operation(revision, 'master', interval);
    const link = document.createElement('a');
    link.href = `/api/masters/${result.id}`;
    link.textContent = `下载 ${result.stop - result.start} 格交接包`;
    element('receipt-info').replaceChildren(link);
    history((await api('library')).masters);
    status('交接包已生成');
}

export async function verify(file) {
    const result = await api('receipts', file);
    element('receipt-info').textContent = `凭条一致 · ${result.frames} 格 · 码值 ${result.min.join('/')} 至 ${result.max.join('/')}`;
    status('已复核视频摘要、画格与目标量程');
}
