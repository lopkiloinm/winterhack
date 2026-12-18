"""Master separate Northstar shorts and a continuous theatrical cut."""
import subprocess as sp
import json
from PIL import Image, ImageDraw, ImageFont
from director import out, base, shots

exports=base/'out'/'LastLight'
exports.mkdir(parents=True,exist_ok=True)
roles=['Find the signal','Read the footage','Build the world','Catch the flaw','Coordinate the crew','Make the film']
voice_delay=[1100,2400,2600,1500,4900,5200]

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))

def run(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args],check=True)

def lettering(title,subtitle):
    path=out/(title+'.png')
    canvas=Image.new('RGBA',(1280,720));d=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',106)
    small=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',20)
    d.text((640,330),title,fill='#ffefcd',font=font,anchor='mm')
    d.text((640,433),'  '.join(subtitle.upper()),fill='#e7b477',font=small,anchor='mm')
    canvas.save(path)
    return path

def chapter(i,name):
    path=out/(name+'.mp4'); info=probe(path)
    assert float(info['format']['duration'])>=17.8,info['format']['duration']
    assert any(s['codec_type']=='audio' for s in info['streams']),name+' missing foley'
    master=out/(name+'.mov')
    if not master.exists():
        run('-i',path,'-i',out/(name+'-vo.mp3'),'-filter_complex',
            f'[0:a]loudnorm=I=-21:TP=-5:LRA=12,afade=t=in:d=0.05,afade=t=out:st=17.85:d=0.15[fx];[1:a]loudnorm=I=-16:TP=-3:LRA=8,adelay={voice_delay[i]}:all=1,apad,atrim=duration=18,asplit[vo][key];[fx][key]sidechaincompress=threshold=0.035:ratio=6:attack=10:release=330[duck];[duck][vo]amix=inputs=2:normalize=0,apad,atrim=duration=18[sound]',
            '-map','0:v','-map','[sound]','-vf','fps=24,scale=1280:720,setsar=1,tpad=stop_mode=clone:stop_duration=0.3','-t','18','-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p','-c:a','pcm_s16le','-ac','2','-ar','48000',master)
    return master

def cut(source,title,subtitle,start,length):
    output=exports/(title+'.mp4')
    run('-i',source,'-ss',str(start),'-i',out/'score.wav','-loop','1','-framerate','24','-i',lettering(title,subtitle),
        '-filter_complex',
        f'[0:v]fade=t=out:st={length-0.88}:d=0.88,tpad=stop_mode=clone:stop_duration=2.5[base];[2:v]format=rgba,fade=t=in:st={length-.5}:d=.6:alpha=1,fade=t=out:st={length+1.8}:d=0.65:alpha=1[type];[base][type]overlay=shortest=1[v];'.replace('d=.6:', 'd=0.6:')+
        f'[1:a]afade=t=in:d=0.45,afade=t=out:st={length-0.5}:d=2.9[m];[0:a][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.92:latency=1[a]',
        '-map','[v]','-map','[a]','-t',str(length+2.5),'-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',output)
    print(output.name,probe(output)['format']['duration'],flush=True)

if __name__=='__main__':
    score=out/'Overture.mp3'
    tempo=float(probe(score)['format']['duration'])/110.5
    run('-i',score,'-af',f'atempo={tempo},loudnorm=I=-24:TP=-5:LRA=12,apad','-t','111','-ar','48000','-ac','2',out/'score.wav')
    parts=[]
    for i,name in enumerate(shots):
        if not (out/(name+'.mp4')).exists():continue
        parts.append(chapter(i,name))
        if not (exports/(name+'.mp4')).exists():cut(parts[-1],name,roles[i],i*18,18)
    if len(parts)==len(shots):
        (out/'assembly.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
        run('-f','concat','-i',out/'assembly.txt','-c','copy',out/'picture.mov')
        cut(out/'picture.mov','The Last Light','A Northstar Film',0,108)
