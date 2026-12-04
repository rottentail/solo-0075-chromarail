import {element} from './inspect.js';

const COLORS = ['#8fbcff', '#ecf39b'];

export function displayScope(data, studio) {
    const canvas = element('wave');
    const ctx = canvas.getContext('2d');
    const plot = {left: 42, right: 585, top: 14, bottom: 280};
    const y = code => plot.bottom - code * (plot.bottom - plot.top) / 255;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = '17px monospace';
    ctx.textAlign = 'right';
    for (const n of [0, 64, 128, 192, 255]) {
        ctx.fillStyle = '#a1a8b6';
        ctx.fillText(String(n), 37, y(n) + 5);
        ruler(ctx, plot, y(n), '#273039', []);
    }
    for (const code of (studio ? [16, 235] : [0, 255])) ruler(ctx, plot, y(code), '#687689', [4, 5]);
    for (const [i, points] of [data.source_wave, data.target_wave].entries()) {
        ctx.fillStyle = COLORS[i];
        const width = (plot.right - plot.left) / data.columns;
        for (const [x, code, count] of points) {
            ctx.globalAlpha = Math.min(.96, .25 + Math.log2(count + 1) * .16);
            ctx.fillRect(plot.left + (x + .5) * width - 2 + i * 2, y(code) - 1, Math.min(5, width), 2);
        }
    }
    ctx.globalAlpha = 1;
    element('scope-area').textContent = `${data.pixels.toLocaleString('zh-CN')} 像素 · ${data.rgb_clipped} 裁剪`;
    element('channels').replaceChildren(...['Y′', 'Cb', 'Cr'].map((name, i) => {
        const row = document.createElement('tr');
        const values = [name, range(data.source[i]), range(data.target[i]), data.source[i].outside];
        for (const [j, value] of values.entries()) {
            const cell = document.createElement('td');
            cell.textContent = value;
            if (j === 3 && value) cell.className = 'alert';
            row.append(cell);
        }
        return row;
    }));
}

function range(channel) {
    return `${channel.min}–${channel.max}`;
}

function ruler(ctx, plot, y, color, dash) {
    ctx.strokeStyle = color;
    ctx.setLineDash(dash);
    ctx.beginPath();
    ctx.moveTo(plot.left, y);
    ctx.lineTo(plot.right, y);
    ctx.stroke();
    ctx.setLineDash([]);
}
