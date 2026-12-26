const box = V.el('div', { parent: root, style: 'position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:#10131c' });
const title = V.el('div', { parent: box, text: 'Made with code' });
title.style.cssText = `color:#fff;font:700 ${V.s(120)}px Arial,sans-serif`;
const bar = V.el('div', { parent: root, style: `position:absolute;left:0;bottom:0;height:${V.s(16)}px;background:#ff5a1f` });
const tl = V.timeline();
tl.fromTo(title, { opacity: 0, y: V.s(60) }, { opacity: 1, y: 0 }, { at: 0.2, dur: 0.7, ease: 'outCubic' });
tl.fromTo(bar, { width: '0%' }, { width: '100%' }, { at: 0, dur: V.duration, ease: 'linear' });
