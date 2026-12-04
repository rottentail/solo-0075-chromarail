import {element} from './inspect.js';

export class Transport {
    constructor(onFrame) {
        this.onFrame = onFrame;
        this.frame = 0;
        this.clip = null;
        this.playing = false;
        this.slider = element('timeline');
        this.slider.addEventListener('input', () => { this.pause(); this.seek(+this.slider.value); });
        element('prev').onclick = () => { this.pause(); this.seek(this.frame - 1); };
        element('next').onclick = () => { this.pause(); this.seek(this.frame + 1); };
        element('play').onclick = () => this.playing ? this.pause() : this.play();
    }

    configure(clip) {
        this.pause();
        this.clip = clip;
        this.frame = 0;
        this.fps = clip.fps[0] / clip.fps[1];
        this.slider.max = clip.frames - 1;
        for (const id of ['play', 'prev', 'next', 'timeline']) element(id).disabled = false;
        this.update();
    }

    seek(value) {
        const frame = Math.max(0, Math.min(value, this.clip.frames - 1));
        if (frame !== this.frame) {
            this.frame = frame;
            this.update();
            this.onFrame();
        }
    }

    update() {
        this.slider.value = this.frame;
        element('position').textContent = `#${String(this.frame).padStart(3, '0')} · ${(this.frame / this.fps).toFixed(3)} 秒`;
    }

    play() {
        if (this.frame >= this.clip.frames - 1) this.seek(0);
        this.playing = true;
        element('play').textContent = '暂停';
        const started = performance.now();
        const first = this.frame;
        this.timer = window.setInterval(() => {
            this.seek(first + Math.floor((performance.now() - started) * this.fps / 1000));
            if (this.frame === this.clip.frames - 1) this.pause();
        }, 100);
    }

    pause() {
        window.clearInterval(this.timer);
        this.playing = false;
        element('play').textContent = '播放';
    }
}
