import {api, operation} from './api.js';
import {element, pointAt, showProbe, showROI, status, viewPNG} from './inspect.js';
import {displayScope} from './scopes.js';
import {Transport} from './transport.js';
import {history, master, verify} from './handoff.js';

let clip, revision, roi, point, ticket = 0, pending = false;
let mediaChange = 0, currentView, scanRun = 0;
const transport = new Transport(refresh);
const fields = ['x0', 'y0', 'x1', 'y1'];
const read = id => element(id).valueAsNumber;

function option(select, value, caption) {
    const item = document.createElement('option');
    item.value = value;
    item.textContent = caption;
    select.append(item);
}

function report(error) {
    if (error.name !== 'AbortError') status(error.message || '无法完成操作', true);
}

async function library(selected) {
    const results = await api('library');
    const select = element('material');
    select.replaceChildren();
    for (const [id, name] of Object.entries(results.demos)) option(select, `demo:${id}`, name);
    for (const id of results.clips) option(select, id, `已登记 · ${id.slice(0, 9)}`);
    select.value = selected ?? 'demo:copper';
    history(results.masters);
}

function resetSurveys() {
    ++scanRun;
    element('hits').replaceChildren();
}

function chooseROI(rect) {
    roi = rect;
    const limits = [clip.width - 1, clip.height - 1, clip.width, clip.height];
    for (const [i, id] of fields.entries()) {
        element(id).max = limits[i];
        element(id).value = (roi ?? [0, 0, clip.width, clip.height])[i];
    }
    showROI(clip, roi);
    resetSurveys();
}

async function openMaterial(loader, selected) {
    const change = ++mediaChange;
    transport.pause();
    pending = true;
    currentView?.abort();
    status('正在登记素材');
    try {
        const loaded = await loader();
        if (change !== mediaChange) return;
        if (selected) await library(loaded.id);
        if (change !== mediaChange) return;
        clip = loaded;
        point = null;
        chooseROI(null);
        const [num, den] = clip.fps;
        element('clip-info').textContent = `${clip.width} × ${clip.height} · ${num}/${den} 帧/秒 · ${clip.frames} 格`;
        element('start').value = 0;
        element('start').max = clip.frames - 1;
        element('stop').max = element('stop').value = clip.frames;
        transport.configure(clip);
        for (const id of ['source-stage', 'target-stage']) element(id).style.aspectRatio = `${clip.width} / ${clip.height}`;
        const matrix = clip.tags.find(tag => /^XCHROMARAILMATRIX=(601|709)$/.test(tag));
        element('sm').value = matrix ? matrix.split('=')[1] : '601';
        element('sr').value = clip.tags.includes('XCOLORRANGE=FULL') ? 'full' : 'studio';
        await apply();
    } catch (error) {
        if (change === mediaChange) report(error);
    } finally {
        if (change === mediaChange) pending = false;
    }
}

async function apply() {
    if (!clip) return;
    const request = ++ticket;
    transport.pause();
    currentView?.abort();
    const encoding = (m, r) => ({matrix: element(m).value, range: element(r).value});
    const updated = await api('interpretations', {clip: clip.id, source: encoding('sm', 'sr'), target: encoding('tm', 'tr')});
    if (request !== ticket || updated.clip !== clip.id) return;
    revision = updated;
    pending = false;
    element('apply').disabled = element('master').disabled = false;
    status(`解释已生效 · ${updated.id.slice(0, 8)}`);
    resetSurveys();
    refresh();
}

async function refresh() {
    if (pending || !revision) return;
    currentView?.abort();
    const control = currentView = new AbortController();
    const frame = transport.frame;
    const scope = element('mask-toggle').checked ? 'mask' : 'target';
    const fetch = (action, fields) => operation(revision.id, action, {frame, ...fields}, control.signal);
    try {
        const [source, target, stats, reading] = await Promise.all([
            fetch('image', {view: 'source'}), fetch('image', {view: scope}),
            fetch('scope', {roi}), point ? fetch('pick', point) : null
        ]);
        if (control.signal.aborted) return;
        viewPNG('source-stage', source);
        viewPNG('target-stage', target);
        element('target-label').textContent = scope === 'mask' ? '黄：码值越界 · 紫：显示裁剪' : '目标回读';
        displayScope(stats, revision.source.range === 'studio');
        if (reading) showProbe(reading);
        else {
            element('probe-point').textContent = '—';
            element('probe-result').textContent = '等待采样';
        }
    } catch (error) { report(error); }
}

function interval() {
    return {start: read('start'), stop: read('stop')};
}

async function scan(event) {
    event.preventDefault();
    if (!revision || pending) return;
    const request = ++scanRun;
    const result = await operation(revision.id, 'scan', {...interval(), roi});
    if (request !== scanRun) return;
    const panel = element('hits');
    const hits = result.rows.filter(row => row.flagged_pixels);
    panel.replaceChildren(hits.length ? `异常 ${hits.length} 格` : '区间内没有异常');
    for (const row of hits) {
        const button = document.createElement('button');
        button.className = 'button hit';
        button.textContent = `#${row.frame} · ${row.flagged_pixels}`;
        button.title = `${row.seconds.toFixed(3)} 秒：${row.code_pixels} 码值越界，${row.rgb_pixels} 显示裁剪`;
        button.onclick = () => { transport.pause(); transport.seek(row.frame); };
        panel.append(button);
    }
}

function selectedMaterial() {
    const id = element('material').value;
    return openMaterial(() => id.startsWith('demo:') ? api(`demos/${id.slice(5)}`, new Blob()) : api(`clips/${id}`));
}

element('material').onchange = selectedMaterial;
element('apply').onclick = () => { if (!pending) apply().catch(report); };
element('mask-toggle').onchange = refresh;
element('clip-file').onchange = event => {
    const file = event.target.files[0];
    if (file) openMaterial(() => api('clips', file), true);
    event.target.value = '';
};
for (const stage of ['source-stage', 'target-stage']) {
    element(stage).onclick = event => {
        if (!clip || pending) return;
        point = pointAt(event, clip);
        refresh();
    };
}
element('region').onsubmit = event => {
    event.preventDefault();
    if (pending || !clip) return;
    const box = fields.map(read);
    if (box[0] >= box[2] || box[1] >= box[3]) return status('选区不能为空', true);
    chooseROI(box);
    refresh();
};
element('whole').onclick = () => { if (clip && !pending) { chooseROI(null); refresh(); } };
element('interval').onsubmit = event => scan(event).catch(report);
element('master').onclick = async () => {
    if (!revision || pending || !element('interval').reportValidity()) return;
    element('master').disabled = true;
    status('正在生成交接包');
    try { await master(revision.id, interval()); } catch (error) { report(error); }
    finally { element('master').disabled = false; }
};
element('receipt-file').onchange = event => {
    const file = event.target.files[0];
    if (file) verify(file).catch(report);
    event.target.value = '';
};
library().then(selectedMaterial).catch(report);
