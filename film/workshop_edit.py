from workshop import work, clips, lengths, script, out, probe
from finish import run
from PIL import Image, ImageDraw, ImageFont

W,H=1920,1080
font='/System/Library/Fonts/Supplemental/Baskerville.ttc'
sans='/System/Library/Fonts/Helvetica.ttc'

def banner(n):
    path=work/f'{n}-title.png'
    im=Image.new('RGBA',(W,H));d=ImageDraw.Draw(im)
    title=script[n-1][2];detail=script[n-1][5]
    if n==1:title,detail='Northstar','THE NORTH POLE’S OTHER WORKSHOP   /   CONCEPT FILM'
    if n==2:title,detail='The other workshop','NORTH POLE   /   SIX AI AGENTS'
    if n==11:title,detail='The best part is building it together.','HOLLY’S BAKERY'
    if n==12:title,detail='Northstar','SIX AI AGENTS   /   ONE CREATIVE WORKSHOP'
    for y in range(675,H):d.line((0,y,W,y),fill=(4,16,24,int(231*((y-675)/405)**.8)))
    if 4<=n<=9:title=f'0{n-3}   /   '+title
    d.text((108,867),title,font=ImageFont.truetype(font,82),fill='#fff4db',anchor='lm')
    d.text((112,960),detail,font=ImageFont.truetype(sans,34),fill='#ffda98',anchor='lm')
    im.save(path);return path

def conform(n):
    length=lengths[n-1];src=clips/f'{n:02}.mp4';part=work/f'edit{n}.mov'
    if part.exists() and part.stat().st_mtime>max(src.stat().st_mtime, __import__('os').path.getmtime(__file__)):return part
    start=length-4.4 if n>=11 else 0.45
    stop=length-.08 if n>=11 else min(7.4,length-1)
    args=['-i',src,'-loop','1','-framerate','24','-i',banner(n)]
    filters=f'[0:v]fps=24,scale=1920:1080:flags=lanczos,setsar=1,tpad=stop_mode=clone:stop_duration=0.4[video];[1:v]format=rgba,fade=t=in:st={start}:d=0.45:alpha=1,fade=t=out:st={stop-.42}:d=0.42:alpha=1[title];[video][title]overlay=shortest=1[v];'
    if n==2:
        args+=['-loop','1','-framerate','24','-i',out/'overview.jpg']
        filters+='[2:v]scale=1920:1080,format=rgba,fade=t=in:st=4:d=0.5:alpha=1,fade=t=out:st=8.7:d=0.5:alpha=1[map];[v][map]overlay=shortest=1[mapout];'
    filters+=f'[0:a]loudnorm=I=-23:TP=-5:LRA=10,aresample=48000,afade=t=in:d=0.08,afade=t=out:st={length-.16}:d=0.16,apad,atrim=duration={length}[fx]'
    audio='[fx]'
    if n!=11:
        voice=work/f'voice{n}.mp3';speed=max(1,float(probe(voice)['format']['duration'])/(length-.83));index=len(args)//2 if n!=2 else 3
        args+=['-i',voice];index=3 if n==2 else 2
        filters+=f';[{index}:a]atempo={speed},loudnorm=I=-15.5:TP=-3:LRA=9,aresample=48000,adelay=420:all=1,apad,atrim=duration={length}[vo];[fx][vo]amix=inputs=2:normalize=0,alimiter=limit=0.92:latency=1[a]';audio='[a]'
    tmp=work/f'temp{n}.mov'
    run(*args,'-filter_complex',filters,'-map','[mapout]' if n==2 else '[v]','-map',audio,'-t',str(length),'-c:v','libx264','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-c:a','pcm_s16le','-ar','48000','-ac','2',tmp)
    tmp.replace(part);print('Edited',n,flush=True);return part

def mix(numbers,filename):
    parts=[conform(n) for n in numbers];duration=sum(lengths[n-1] for n in numbers)
    listing=work/'edl.txt';listing.write_text(''.join(f"file '{p.name}'\nduration {lengths[n-1]}\n" for n,p in zip(numbers,parts)))
    tempo=float(probe(work/'score.mp3')['format']['duration'])/sum(lengths)
    offset=sum(lengths[:numbers[0]-1]);level=-19 if numbers==[11] else -25
    filters=f'[1:a]atempo={tempo},loudnorm=I={level}:TP=-5:LRA=10,aresample=48000,apad,atrim=start={offset}:duration={duration},asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st={duration-1.4}:d=1.4[score];[0:a][score]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.94:latency=1[a]'
    tmp=work/filename
    run('-f','concat','-i',listing,'-i',work/'score.mp3','-filter_complex',filters,'-map','0:v','-map','[a]','-t',str(duration),'-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',tmp)
    info=probe(tmp);assert all(abs(float(s['duration'])-duration)<.15 for s in info['streams'])
    run('-xerror','-i',tmp,'-f','null','-');tmp.replace(out/filename);print(filename,'ready',flush=True)

if __name__=='__main__':
    mix([11],'Holly.mp4');mix(list(range(1,13)),'Workshop.mp4')
