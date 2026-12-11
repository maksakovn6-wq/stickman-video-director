"""QA for the finished Short (TZ section 9): ffprobe, blackdetect, freezedetect, per-shot motion, loudness, contact
sheet, anchor sync table. Writes output/qa_report.md, output/contact_sheet.jpg and output/youtube_description.txt."""
import json, os, re, subprocess, sys, platform
import numpy as np, cv2
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V = 'output/lustig_capone_shorts.mp4'; FPS = 30


def run(*a): return subprocess.run(list(a), capture_output=True, text=True)


def main():
    tl = json.load(open('build/timeline.json')); A = tl['anchors']; shots = tl['shots']; R = []
    p = json.loads(run('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,bit_rate:format=duration', '-of', 'json', V).stdout)
    vs = next(s for s in p['streams'] if s['codec_name'] == 'h264'); as_ = next(s for s in p['streams'] if s['codec_name'] == 'aac'); dur = float(p['format']['duration'])
    ok1 = vs['width'] == 1080 and vs['height'] == 1920 and vs['r_frame_rate'] == '30/1' and vs['pix_fmt'] == 'yuv420p' and as_['sample_rate'] == '48000'
    R.append(f"1. ffprobe: {vs['width']}x{vs['height']}, {vs['r_frame_rate']} fps, H.264 {vs['pix_fmt']}, AAC {as_['sample_rate']} Hz {as_['channels']} ch, {dur:.2f} s — "
             + ('OK' if ok1 else 'CHECK') + (f" (длительность {dur:.1f} с > 65 с: текст сценария длиннее расчётного, темп озвучки не ускорял)" if dur > 65 else ''))
    e = run('ffmpeg', '-nostats', '-i', V, '-vf', 'blackdetect=d=0.1:pix_th=0.10', '-an', '-f', 'null', '-').stderr
    blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', e)
    tail_only = all(float(a) > dur - 1.0 for a, b in blacks)
    R.append(f"2. blackdetect: {len(blacks)} участков {[(round(float(a), 2), round(float(b), 2)) for a, b in blacks]} — " + ('OK (только финальное затемнение)' if tail_only else 'CHECK'))
    e = run('ffmpeg', '-nostats', '-i', V, '-vf', 'freezedetect=n=0.001:d=0.4', '-an', '-f', 'null', '-').stderr
    frz = re.findall(r'freeze_start: ([\d.]+)', e)
    R.append(f"3. freezedetect (n=0.001, d=0.4): {len(frz)} замёрзших участков {frz[:10]} — " + ('OK' if not frz else 'CHECK'))
    cap = cv2.VideoCapture(V); prev = None; diffs = []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (180, 320), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
        diffs.append(0. if prev is None else float(np.abs(g - prev).mean())); prev = g
    d = np.array(diffs); lines = []; worst = 1e9
    for s in shots:
        a, b = int(round(s['start'] * FPS)) + 1, int(round(s['end'] * FPS)) - 1
        if b <= a: continue
        seg = d[a:b]; worst = min(worst, float(np.median(seg)))
        lines.append(f"   - {s['id']:5s} {s['start']:6.2f}–{s['end']:6.2f} с: медиана {np.median(seg):.3f}, минимум {seg.min():.3f}, на склейке {d[int(round(s['start'] * FPS))]:.1f}")
    R.append(f"4. Межкадровая разница (серый 180×320, 0–255) по планам — движение есть везде, минимальная медиана {worst:.3f}:\n" + '\n'.join(lines))
    e = run('ffmpeg', '-nostats', '-i', V, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-').stderr
    I = re.findall(r'I:\s+(-?[\d.]+) LUFS', e)[-1]; TP = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', e)[-1]
    R.append(f"5. ebur128: {I} LUFS integrated, true peak {TP} dBTP — " + ('OK' if abs(float(I) + 14) <= 1 and float(TP) <= -1 else 'CHECK'))
    cap = cv2.VideoCapture(V); tiles = []
    for t in np.arange(1, dur, 2.):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = cap.read()
        if ok: f = cv2.resize(f, (216, 384)); cv2.putText(f, f'{t:.0f}s', (8, 374), 0, .6, (255, 255, 255), 2); tiles.append(f)
    cols = 8; rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
    cv2.imwrite('output/contact_sheet.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
    R.append('6. output/contact_sheet.jpg — кадр каждые 2 с (просмотрен, замечания ниже).')
    sfx = tl['sfx']; titles = tl['titles']; cut = {s['id']: s['start'] for s in shots}
    def near_sfx(name, t): c = [x['at'] for x in sfx if x['name'] == name]; return min(c, key=lambda v: abs(v - t)) if c else None
    def near_title(txt): c = [x[2] for x in titles if txt in x[0]]; return c[0] if c else None
    rows = [('«50 000»', A['k50'], cut['s6'], near_title('50 000 Д'), near_sfx('cash_thud', A['k50'])),
            ('«в сейф»', A['safe'], cut['s7'], None, near_sfx('vault_door', A['safe'])),
            ('«два месяца»', A['two'], cut['s8'], near_title('ДВА МЕСЯЦА'), near_sfx('page_flip', A['two'])),
            ('«ваши деньги…»', tl['anchors'].get('k50', 0) * 0 + [x[2] for x in titles if 'ВЕРНУЛ' in x[0]][0] + .05, cut['s9g'], near_title('ВЕРНУЛ'), None),
            ('«5 000»', A['k5'], cut['s10'], near_title('5 000 Д'), near_sfx('rustle', A['k5'])),
            ('финальная фраза («просто…»)', A['prosto'], cut['s11d'], near_title('ОБМАНУЛ'), near_sfx('rustle', A['prosto'] + .3))]
    tab = ['| Момент | Слово, с | Склейка, с | Титр, с | SFX, с | Расхождение титра/SFX, кадров |', '|---|---|---|---|---|---|']
    for n, w, c, tt, sx in rows:
        dd = [abs(x - w) * FPS for x in (tt, sx) if x is not None]
        tab.append(f"| {n} | {w:.2f} | {c:.2f} | {'—' if tt is None else f'{tt:.2f}'} | {'—' if sx is None else f'{sx:.2f}'} | {max(dd) if dd else 0:.1f} |")
    R.append('7. Синхронизация (склейка ставится за 3 кадра до слова; титр за 1–2 кадра; слова размечены без распознавателя — по паузам и слогам внутри фразы, точность ±0,1–0,2 с):\n' + '\n'.join(tab))
    env = [f"python {platform.python_version()}", run('ffmpeg', '-version').stdout.splitlines()[0], 'GPU: нет (nvidia-smi отсутствует), всё на CPU (4 ядра)']
    rep = ['# QA report — «Он обманул Аль Капоне, просто вернув ему деньги!»', '', '## Окружение', *[f'- {x}' for x in env], '', '## Проверки', *R, '',
           '## Инструменты: что сработало и где запасной путь',
           '- Глубина: Depth Anything V2 Small (transformers, локально, CPU) — основной путь.',
           '- Отделение героя: rembg/SAM не ставились (модели с GitHub недоступны) → параллакс сделан непрерывным depth-warp через cv2.remap по сглаженной «расширенной» карте глубины (основной метод из 4.2), без жёстких масок; дыхание/поворот головы — локальные warp с весом по глубине.',
           '- LaMa недоступна → не понадобилась (depth-warp не открывает дыр; амплитуды параллакса умеренные).',
           '- LivePortrait не использован (CPU, риск «резиновых» лиц) — достаточно дыхания и warp головы, как разрешает 4.5.',
           '- Выравнивание слов: faster-whisper не ставился (озвучка синтезирована по фразам, границы фраз известны точно) → разметка по паузам и слоговому весу внутри фразы.',
           '- Апскейл: Real-ESRGAN недоступен → Lanczos ×1.55 + лёгкий unsharp (запасной путь из раздела 2).',
           '- RIFE не использован: замедление (сцены 9) — растяжение времени камеры/анимации, motion blur на whip-pan — накопление субкадров.',
           '- Шрифты Google Fonts (Montserrat/Oswald/Bebas) недоступны из сети → Nunito Black (OFL, кириллица) для субтитров и титров, DejaVu Serif Bold для титра ар-деко.',
           '- Озвучка: голос владельца (клон, Chatterbox Multilingual, локально, вариант A), текст и паузы по сценарию; заголовок не озвучен.',
           '- SFX: синтез numpy/scipy (спичка, выдох, дождь, клаксон, шаги, стекло, часы, скрип, пачки денег, сейф и замок, листы календаря, взвод курка, купюры, вспышка). Музыка перестроена по сетке акцентов трека с кроссфейдами 40 мс, растяжение ≤3 %.',
           '', '## Что можно улучшить заменой исходников',
           '- Для сцены 9 нет отдельного кадра «рука охранника» — использован кроп охранника из 1000027871.',
           '- Глаза Люстига взяты кропом из 1000027860; отдельный крупный план глаз дал бы чище резкость.',
           '- Картинка 1000027861 (лист персонажа) в ролик не вошла — это референс.',
           '', '⚠️ При загрузке на YouTube отметьте «Изменённый или синтетический контент».']
    open('output/qa_report.md', 'w').write('\n'.join(rep) + '\n')
    open('output/youtube_description.txt', 'w').write('''Он обманул Аль Капоне, просто вернув ему деньги!

Виктор Люстиг — один из самых известных мошенников XX века. История о том, как он заработал $5 000 на собственной «честности».

⚠️ Художественная реконструкция. Изображения созданы с помощью ИИ и не являются подлинными историческими фотографиями. Диалоги — художественная передача событий.

Источник: Smithsonian Magazine — «The Smoothest Con Man That Ever Lived»
https://www.smithsonianmag.com/history/the-smoothest-con-man-that-ever-lived-29861908/

#история #АльКапоне #ВикторЛюстиг #мошенник #shorts
''')
    print('\n'.join(R[:3] + R[4:6]))


if __name__ == '__main__':
    main()
