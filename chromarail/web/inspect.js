export const element = id => document.getElementById(id);

export function status(message, error = false) {
    element('status').textContent = message;
    element('status').classList.toggle('error', error);
}

export function viewPNG(stage, blob) {
    const image = element(stage).querySelector('img');
    if (image.dataset.blob) URL.revokeObjectURL(image.dataset.blob);
    image.src = image.dataset.blob = URL.createObjectURL(blob);
}

export function pointAt(event, clip) {
    const bounds = event.currentTarget.querySelector('img').getBoundingClientRect();
    return {
        x: Math.min(clip.width - 1, Math.max(0, Math.floor((event.clientX - bounds.left) * clip.width / bounds.width))),
        y: Math.min(clip.height - 1, Math.max(0, Math.floor((event.clientY - bounds.top) * clip.height / bounds.height)))
    };
}

export function showProbe(data) {
    element('probe-point').textContent = `${data.point.join(', ')} · #${data.frame}`;
    const rows = [['原片 Y′CbCr', data.source.join(' / ')], ['目标 Y′CbCr', data.target.join(' / ')],
        ['原片越界', directions(data.outside, ['Y′', 'Cb', 'Cr'])],
        ['显示裁剪', directions(data.clipping, ['R′', 'G′', 'B′'])]];
    element('probe-result').replaceChildren(...rows.map(([label, value], i) => {
        const row = document.createElement('div');
        row.className = `probe-row${i >= 2 && value !== '无' ? ' alert' : ''}`;
        const text = document.createElement('strong');
        text.textContent = value;
        row.append(label, text);
        return row;
    }));
}

function directions(flags, labels) {
    return flags.flatMap((value, i) => value ? [`${labels[i]} ${value > 0 ? '↑' : '↓'}`] : []).join(' · ') || '无';
}

export function showROI(clip, roi) {
    const border = element('roi-overlay');
    border.hidden = !roi;
    if (roi) {
        const [left, top, right, bottom] = roi;
        Object.assign(border.style, {left: `${left / clip.width * 100}%`, top: `${top / clip.height * 100}%`,
            width: `${(right - left) / clip.width * 100}%`, height: `${(bottom - top) / clip.height * 100}%`});
    }
}
