"""Separate narrated workflow concept. Never replace the Christmas short."""
from animate import api, backup, beats, folder, work
from finish import probe, run
from PIL import Image, ImageDraw, ImageFont
import uuid, requests, concurrent.futures, sys


def render():
    serif=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',48)
    sans=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',21)
    sequence=[]
    for i,(source,step,output,_) in enumerate(cues):
        sequence.append(f"file '../{beats[source-1][0]}.mov'\nduration 12\n")
        card=Image.new('RGBA',(1280,720));draw=ImageDraw.Draw(card)
        if step:
            for y in range(460,720):draw.line((0,y,1280,y),fill=(5,13,20,round(230*((y-460)/260)**.85)))
            draw.text((68,570),step,font=sans,fill='#fed093')
            draw.text((66,603),output,font=serif,fill='#fff4dd')
            if 3<=i<=8:
                for j in range(6):draw.rectangle((68+j*48,674,108+j*48,677),fill='#ffc67d' if j<=i-3 else '#777875')
        card.save(edit/f'{i}.png')
        voicefile=edit/f'{i}.mp3';duration=float(probe(voicefile)['format']['duration'])
        speed=max(1,duration/10.95)
        wait=round(1000*min(11.7-duration/speed,3.4 if i==10 else .65))
        run('-i',voicefile,'-af',f'atempo={speed},loudnorm=I=-16:TP=-3:LRA=9,aresample=48000,adelay={wait}:all=1,apad','-ac','2','-t','12',edit/f'{i}.wav')
    (edit/'sequence.txt').write_text(''.join(sequence))
    (edit/'speech.txt').write_text(''.join(f"file '{i}.wav'\n" for i in range(12)))
    (edit/'titles.txt').write_text(''.join(f"file '{i}.png'\nduration 12\n" for i in range(12))+"file '11.png'\n")
    score=work/'score.mp3';tempo=float(probe(score)['format']['duration'])/144
    command=[]
    for name in ('sequence','speech','titles'):command+=['-f','concat','-safe','0','-i',edit/(name+'.txt')]
    run(*command,'-i',score,'-filter_complex',
        '[2:v]fps=24,format=rgba[card];'+
        "[0:v][card]overlay=enable='between(mod(t,12),0.5,6.5)',fade=t=out:st=142.9:d=1.1[v];"+
        f'[3:a]atempo={tempo},loudnorm=I=-23:TP=-5:LRA=11,aresample=48000,apad[m];'+
        '[1:a]asplit[vo][key];[0:a][m]amix=inputs=2:duration=first:normalize=0[bed];[bed][key]sidechaincompress=threshold=0.035:ratio=5:attack=15:release=400[duck];[duck][vo]amix=inputs=2:normalize=0,alimiter=limit=0.91:latency=1,afade=t=out:st=142:d=2[a]',
        '-map','[v]','-map','[a]','-t','144','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-movflags','+faststart',edit/'cut.mp4')
    result=probe(edit/'cut.mp4');assert abs(float(result['format']['duration'])-144)<.2
    (edit/'cut.mp4').replace(folder/'Northstar.mp4')
    print('Published',result['format']['duration'])

edit=work/'briefing';edit.mkdir(exist_ok=True)
# source scene, slate, deliverable, narration
cues=[
(1,'NORTHSTAR','Six AI agents. One film.',"Welcome aboard Northstar. I'm Claus, your producer. We're six AI agents who turn a creative brief into a finished film."),
(2,'CHRISTMAS EVE','The village cinema',"Every Christmas, this village watches its home movies together. Our projectionist saves one for after everyone goes home."),
(3,'THE BRIEF','Finish the missing ending',"That's his daughter. And that's where the film breaks. He gives us the surviving footage and one request. Let her whale fly."),
(8,'01   /   CLAUS     •     PRODUCER','Brief to production plan',"Step one. I turn his request into a shot list, assign each shot to an agent, and set our deadline. Midnight. Naturally."),
(4,'02   /   POLARIS     •     RESEARCH','Source material to reference pack',"Step two. Polaris, our research agent, searches the family archive for the original whale. He sends the closest matches to Prism."),
(5,'03   /   PRISM     •     VIDEO ANALYSIS','Frames to motion notes',"Step three. Prism compares the footage frame by frame. See that mitten? The girl flicks the tail on purpose. Prism marks the timing for Frost."),
(6,'04   /   FROST     •     3D DESIGN','Motion notes to a 3D model',"Step four. Frost builds a three-dimensional whale from those references. He gives the tail a movable joint, then hands the model to Aurora."),
(9,'05   /   AURORA     •     VIDEO PRODUCTION','Model and shot list to rough cut',"Step five. Aurora animates the model, cuts the shots together and adds sound. Before we screen her first draft, one last safety check."),
(7,'06   /   KRAMPUS     •     QUALITY CONTROL','Rough cut to revision notes',"Step six. Krampus compares the draft with the original. The tail is too straight. He flags that shot. Aurora makes one small correction."),
(10,'DELIVERY     /     AURORA','Revised shot to final MP4',"Aurora replaces just that shot and exports the film. Now, please direct your attention to the sky."),
(11,'','',"That's his daughter. She spotted her whale from the last train home."),
(12,'NORTHSTAR     /     WORKFLOW CONCEPT','One brief. Six AI agents.',"And if you're wondering who took the family picture this year, it wasn't Aurora. For once, she was in it.")]

def voice(i):
    dest=edit/f'{i}.mp3'
    if dest.exists():return
    row=api(dict(taskType='audioInference',taskUUID=str(uuid.uuid4()),model='google:gemini@3.8-flash-tts',includeCost=True,speech={'text':cues[i][3],'voice':'Orus'}),credential=backup())
    r=requests.get(row['audioURL'],timeout=90);r.raise_for_status();dest.write_bytes(r.content)
    print(i,probe(dest)['format']['duration'],row.get('cost'),flush=True)

if __name__=='__main__' and 'voice' in sys.argv:
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(voice,range(len(cues))))
