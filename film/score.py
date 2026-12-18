"""Master the six campaign stems and an instrumental for custom briefs."""
import json
import subprocess
from pathlib import Path

for index, name in enumerate([*json.loads(Path('spots.json').read_text()), 'Instrumental']):
    args = ['ffmpeg','-loglevel','error','-y','-ss',str(index*17),'-t','15','-i','cue16.mp3']
    mix = '[0:a]loudnorm=I=-23:TP=-3:LRA=8,afade=t=in:d=0.2,afade=t=out:st=13:d=2[bed]'
    if name != 'Instrumental':
        args += ['-i',name+'.mp3']
        mix += ';[1:a]loudnorm=I=-16:TP=-2:LRA=7,adelay=550:all=1[vo];[bed][vo]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.91'
    else:
        mix += ';[bed]volume=1.5'
    subprocess.run(args+['-filter_complex',mix,'-ar','48000','-b:a','192k','public/'+name+'.mp3'],check=True)
