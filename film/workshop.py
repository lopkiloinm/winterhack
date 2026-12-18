"""Northstar factory shoot. Reuse accepted task IDs on restart."""
from factory import base, out, file, ref, sets, api, backup
from finish import probe
import ast, concurrent.futures, json, time, uuid, requests, sys

work=base/'dailies'/'workshop';work.mkdir(exist_ok=True)
clips=out/'clips';clips.mkdir(exist_ok=True)
script=[ast.literal_eval(line.rstrip(',];')+']') for line in (out.parent/'factory.html').read_text().splitlines() if line.startswith('[') and line[1].isdigit()]
assert len(script)==12
lengths=[10,13,13,13,13,13,14,15,16,12,15,13]
beats=[
['Slow majestic push toward the whole rotating planet in black space, one tiny gold shooting star.', 'Sleigh whizzes inches past lens with doppler bells, bank after it toward Arctic.','Accelerate vertically through cloud canyons following gold trail, extreme parallax.','Plunge into blizzard, macro ice streaks past, clear to amber lights below. One seamless continuous accelerating FPV take, no cuts.'],
['Skim a snowy ridge then crane high to reveal the vast Christmas workshop valley.','Settle overhead. Six buildings light up in order along a golden conveyor; steam trains travel.','Dive toward the lit archway behind a red envelope.'],
['Empty bakery, Holly looks out at the long line across the street.','Holly pipes a perfect curl of icing and sighs.','Over her shoulder she photographs the cottage.','A glowing red envelope folds itself out of her laptop.','Race with envelope through town into brass tube.'],
['The elf catches the letter without looking up from his watch.','Snap to an overhead shot of his hands opening production cards.','Macro brass chutes divide five gold coins.','Pull back as Claus yanks lever sending envelope right.'],
['Elf swings from upside down, examining the letter.','Tiny competing bakeries spring up around her.','Swoop with her through flying review slips.','She smiles at a photo of hands building together, folds notes into paper plane and launches it right.'],
['The elf catches a paper plane.','Circle behind her to reveal competing bakery commercials, all static finished houses.','Macro she freezes film in her loupe.','She sketches biscuit walls flying together and rolls blueprint to right.'],
['Unroll blueprint with a flourish.','Follow piping nozzle icing a biscuit.','Orbit delicate wireframe cottage above desk.','Candy chimney lowered by miniature crane.','He adjusts a gumdrop and his tool belt topples a village behind him. Hold deadpan.'],
['Small elf directs a gigantic soundstage.','Fly through airborne biscuit walls.','She conducts a mechanical orchestra.','Overhead hands splice physical frames.','She pushes the film tin to camera right then gives lens an offended look.'],
['Grumpy elf sits alone in inspection cinema.','He puts on glasses.','Over shoulder the first shot shows snow and no product, compare to his photo.','Stamp red X on film with a huge thud.','Throw lever, tin flies LEFT in reverse.'],
['Track the single rejected film tin racing backwards.','Female film director elf replaces snow shot with biscuit.','Elderly critic elf permits himself a tiny smile, green light.','Producer elf ties gold ribbon around present; push into gold bow.'],
['Biscuit hurtles into lens shedding sugar, dodge it at last moment.','Sweeping orbit as hundreds of edible panels fly together to build one gingerbread village, icing unfurls.','Match cut little hand placing red gumdrop on roof.','Pull out to family laughing around the house. Hold warm hero product framing for last three seconds.'],
['Baker opens present at laptop and beams.','Hundreds of letters engulf the elf producer, who straightens tie and looks into camera.','Zoom backwards out of snow through clouds into space. Hold Earth with golden polar light.']]
score='''160 seconds, instrumental Christmas adventure commercial score, no words or vocals. Memorable three-note celesta motif, expressive live symphony, restrained dynamics leaving space for speech. [0:00-0:23] celestial shimmer then accelerating sleigh bells and soaring brass reveal. [0:23-0:36] wistful solo clarinet. [0:36-1:29] clockwork pizzicato ostinato travels through playful woodwinds, marimba and brass. [1:29-1:44] cinematic crescendo. [1:44-2:00] sudden comic hush, grumpy bassoon. [2:00-2:12] galloping strings and triumphant release. [2:12-2:27] beautiful intimate piano waltz blooms into sweeping family theme. [2:27-2:40] festive reprise and sparkling resolved cadence.'''

def shoot(n):
    music=n==0;name=f'{n:02}'
    dest=work/'score.mp3' if music else clips/(name+'.mp4');ticket=work/(name+'.json')
    if dest.exists():return
    if ticket.exists():ident=json.loads(ticket.read_text())['id'];row={}
    else:
        ident=str(uuid.uuid4());task=dict(taskUUID=ident,deliveryMethod='async',includeCost=True)
        if music:task.update(taskType='audioInference',model='google:lyria@3-pro',positivePrompt=score)
        else:
            actions=beats[n-1];length=lengths[n-1];assert len(actions)==len(sets[n-1][2])
            prompt='Original cinematic Christmas commercial. Animate each storyboard in sequence with full physical motion, not stills. Match reference faces, pointed elf ears, outfits, lighting and scale. No text or logos. Only synchronized spatial foley and atmospheric sound, no dialogue or score. '+('Photoreal planetary flight. ' if n==1 else 'Tactile stop motion miniature photography; cut on action. ')
            prompt+=' '.join(f'{round(j*length/len(actions),1)}s @Image{j+1}: {a}' for j,a in enumerate(actions))
            task.update(taskType='videoInference',model='bytedance:seedance@2.6',width=1280,height=720,duration=length,settings={'audio':True,'operation':'reference'},inputs={'referenceImages':[ref(file(n,k+1)) for k in range(len(actions))]},positivePrompt=prompt)
        row=api(task,credential=backup());ticket.write_text(json.dumps({'id':ident}));print(name,'accepted',flush=True)
    for _ in range(150):
        url=row.get('audioURL' if music else 'videoURL')
        if url:
            r=requests.get(url,timeout=150);r.raise_for_status();tmp=dest.with_suffix('.part');tmp.write_bytes(r.content);info=probe(tmp)
            if not music:assert abs(float(info['format']['duration'])-lengths[n-1])<0.3 and {'audio','video'}<=set(s['codec_type'] for s in info['streams'])
            tmp.replace(dest);ticket.write_text(json.dumps({'id':ident,'cost':row.get('cost')}));print(name,'ready',row.get('cost'),flush=True);return
        if row.get('status') in ('failed','error'):raise RuntimeError(name+' failed')
        time.sleep(12)
        try:row=api(dict(taskType='getResponse',taskUUID=ident),credential=backup())
        except requests.RequestException:continue
    raise TimeoutError(name)

tight={1:'Every December, letters flood the North Pole. A bicycle. A puppy. A pony. And then there are the entrepreneurs.',3:'Meet Holly. Exceptional at gingerbread. Advertising? Less so. She sends us a product photo, her goal, and a budget.',5:'Polaris compares competitors and customer reviews. She finds a clue for Prism. Families aren’t buying gingerbread. They’re buying an afternoon together.',6:'Prism studies rival ads frame by frame. Every opening shows a finished house. Her storyboard for Frost? Show the magic of building it.',7:'Frost builds a 3D model, lights the set and plans the camera moves. We catch mistakes before spending a credit on video. Usually.',8:'Aurora turns those assets into moving shots, creates music and narration, then edits a rough cut for Krampus. A whole film studio. Three inches tall.',10:'Aurora replaces only the rejected shot. Krampus checks it again. One small fix instead of a costly remake. And there we are.'}

def voice(n):
    if n==11:return
    dest=work/f'voice{n}.mp3'
    if dest.exists():return
    row=api(dict(taskUUID=str(uuid.uuid4()),taskType='audioInference',includeCost=True,model='google:gemini@3.8-flash-tts',speech=dict(voice='Orus',text=tight.get(n,script[n-1][4]))),credential=backup())
    r=requests.get(row['audioURL'],timeout=60);r.raise_for_status();dest.write_bytes(r.content);print('VO',n,probe(dest)['format']['duration'],row.get('cost'),flush=True)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        if 'vo' in sys.argv:list(pool.map(voice,range(1,13)))
        else:list(pool.map(shoot,map(int,sys.argv[1:])))
