"""Gives a two-host narration one voice: the second host's lines are moved to the first host's pitch, vocal-tract size and tone.
usage: python onevoice.py narration.wav work_dir  ->  work_dir/one.wav (same timing as the recording)"""
import sys, numpy as np, parselmouth as pm
from parselmouth.praat import call
SECOND = [(6.2, 8.0), (8.38, 11.5), (11.85, 14.25), (28.38, 29.72), (41.1, 46.32), (54.05, 59.93)]
s = pm.Sound(sys.argv[1]); SR = int(s.sampling_frequency); x = s.values[0].copy(); on = np.zeros(len(x), bool)
for a, b in SECOND: on[int(a * SR):int(b * SR)] = True
one, two = x[~on], x[on]
f0 = lambda y: (lambda p: np.median(p[p > 0]))(pm.Sound(y, SR).to_pitch_ac(time_step=.01, pitch_floor=70, pitch_ceiling=420).selected_array['frequency'])
y = call(pm.Sound(np.where(on, x, 0), SR), 'Change gender', 75, 420, .84, f0(one), 1.0, 1.0).values[0]; y = np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]
def spec(z): n = 4096; q = z[:len(z) // n * n].reshape(-1, n); q = q[np.abs(q).max(1) > .05]; return (np.abs(np.fft.rfft(q * np.hanning(n))) ** 2).mean(0)
f = np.fft.rfftfreq(4096, 1 / SR); c = np.geomspace(90, 14000, 24); band = lambda p: np.array([10 * np.log10(p[(f > k / 1.2) & (f < k * 1.2)].mean()) for k in c]); d = band(spec(one)) - band(spec(y[on])); d -= d[(c > 200) & (c < 4000)].mean(); d = np.convolve(np.pad(d, 1, 'edge'), [.25, .5, .25], 'valid').clip(-7, 7)
F = np.fft.rfft(y); y = np.fft.irfft(F * 10 ** (np.interp(np.fft.rfftfreq(len(y), 1 / SR), c, d) / 20), len(y)); y *= np.sqrt((one ** 2).mean() / (y[on] ** 2).mean())
out = np.where(on, y, x); out *= min(1, .97 / np.abs(out).max()); pm.Sound(out, SR).save(sys.argv[2] + '/one.wav', 'WAV'); print('pitch', round(f0(one)), 'and', round(f0(y[on])), 'tone change dB', d.round(1).min(), d.round(1).max())
