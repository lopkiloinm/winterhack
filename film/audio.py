import ast,uuid,sys,requests,concurrent.futures
from pathlib import Path
lines=ast.literal_eval(next(x.value for x in ast.parse(Path('voice.py').read_text()).body if isinstance(x,ast.Assign)))
key=next(l.split('=',1)[1].strip().strip('\"\'') for l in Path('../.env').read_text().splitlines() if l.startswith('RUNWARE_API_KEY='))
def gen(i):
    spot = isinstance(i, str)
    dest=Path(f'{i}.mp3' if spot else f'cue{i}.mp3')
    if dest.exists():return
    task=dict(taskType='audioInference',taskUUID=str(uuid.uuid4()),includeCost=True)
    if i==16:
        task.update(model='google:lyria@3-pro',positivePrompt='''128 second instrumental cinematic product launch score. No vocals, no speech. D minor, 120 bpm, precise mechanical ticks and a memorable four-note rising string motif. Wide dynamics and space for a narrator.
[0:00 - 0:16] A deep orchestral impact, glass harmonics and pulsing bass, dramatic reveal.
[0:16 - 1:04] Restrained staccato cellos, clockwork percussion, gradual tension.
[1:04 - 1:36] Soaring analog arpeggios, brass swells and cinematic drums.
[1:36 - 2:04] Epic orchestral climax with heroic low horns and strings.
[2:04 - 2:08] Single massive resolving hit and echo.''')
    else:task.update(model='google:gemini@3.8-flash-tts',speech=dict(text=spots[i][1] if spot else lines[i],voice='Orus'))
    r=requests.post('https://api.runware.ai/v1',json=[task],headers={'Authorization':'Bearer '+key},timeout=210)
    j=r.json();d=j.get('data',[{}])[0] if j.get('data') else {}
    if not d.get('audioURL'):
        print(i,r.status_code,[(e.get('code'),str(e.get('message')).replace(key,'***')[:180]) for e in j.get('errors',[])],flush=True);return
    audio=requests.get(d['audioURL'],timeout=60);audio.raise_for_status();dest.write_bytes(audio.content);print(i,d.get('cost'),len(audio.content),flush=True)
if __name__ == '__main__':
    import json
    spots = json.loads(Path('spots.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(gen, spots if sys.argv[1:] == ['spots'] else map(int,sys.argv[1:])))
