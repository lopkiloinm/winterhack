import base64, concurrent.futures, json, time, uuid, requests, subprocess
from christmas import beats, folder, api, base

work=base/'dailies'/'christmas'
work.mkdir(exist_ok=True)
notes=[
'Close on the weathered fingertip. Two distinct taps on the brass projector, pause. The firefly taps back twice, straightens her long red scarf and spins the crank with both arms. Sprockets catch, lamp ignites. Track a shaft of warm light through booth dust until it fills the frame.',
'Float from behind the firefly over the snowy crowd. The monochrome dog on the movie screen snatches the Christmas roast and runs. Wave of delighted laughter. Reverse close on Aurora deliberately watching the faces instead of the screen; she grins, bows. Christmas bells as the projector slows.',
'Macro push THROUGH the film frame to the flickering home movie. The little girl in red mittens climbs on a chair and tosses a handmade gold whale upward. Snap! Film tears to white at release. Cut back to the old fingers catching the loose film. He leaves. Firefly looks at the torn frame then lights up with an idea.',
'Follow the white owl plunging between toppling stacks. Film cans roll after him like an avalanche; he tumbles upside down into a box. Stillness. A feather floats down. He pops back up holding the little whale by a red thread and sneezes a cloud of dust. End tight on crooked stitched tail.',
'Follow the red thread to a matching detail under the moth’s loupe. She shuttles film back and forth with tiny paws. Inside the magnified image the red mitten flicks the floppy whale tail left, right, left. Focus pulls to her delighted eyes widening behind the spectacles. She gestures urgently off right.',
'Dolly at workbench height alongside a curling wood shaving. Rapid match cuts as the beaver planes wood, bends a rib over kettle steam and stretches gold tissue over the rib cage. His broad tail knocks over a tin. He raises the flawless gold whale, perfectly straight tail balanced on one finger, and beams.',
'Comedic timing. Firefly proudly demonstrates the straight tailed whale gliding perfectly. Goat yawns loudly. He lifts the battered original. Its limp tail swings and slaps his nose with a tiny wet pop. Hold deadpan. Firefly giggles. He deliberately repeats the gag. She snips one stitch on the perfect tail. Distinct scissor snip.',
'Camera races along roof as conductor fox checks his pocket watch, a train whistles below. Baton drops, moth swings lens in line, beaver hauls rope. Gust of snow blows the projector bulb loose. Follow bulb as it bounces on three tiles, tink tink tink, then disappears down chimney. Everyone freezes. Wind only.',
'Tiny firefly strains to light the projector housing. Wind almost snuffs her out. Goat tenderly cups hooves around her. A quiet look between them. Amber light grows steadily until a brilliant shaft fires out into falling snow. Ride the light out across the rooftops. Amplified tiny heartbeat, then projector rattling.',
'Hold the majestic wide as the enormous translucent gold whale SWIMS with real weight, arching over chimney tops, shedding gold dust and lighting the village windows. Its floppy red-stitched tail swings around and taps its own nose. The old man doubles over with helpless happy laughter. A matching laugh echoes behind him. He turns.',
'Two gentle taps. Close on red mittens making the cardboard whale slap its own nose. Rack focus to the grown daughter smiling through tears. Dad realizes who it is. He crosses the room in three quick steps and embraces her tightly. Hold on her mitten clutching the back of his sweater. Snow melts on wool. No words.',
'Christmas morning. Six friends fidget for a group portrait. The tiny firefly in the scarf flutters out towards camera to take the picture. A red mitten tenderly scoops her back into the center. Friends squeeze in to hug her. The whale slips over the beaver’s eyes. Everybody laughs. Camera shutter double click and a brief flash, hold the happy pose.'
]
look='''Animate the supplied frame as an original theatrical Christmas stop-motion film. Keep the exact handmade puppets, faces, costumes, sizes and miniature set. Physical puppet acting on twos, smooth camera, motivated cuts, momentum and expressive pauses. No speech, no singing, no music, no written words. Only synchronized foley, ambience and wordless reactions. '''
score='''144 second instrumental orchestral Christmas short film score. Absolutely no vocals, no speech. A distinctive two-tap rhythm answered by three celesta notes. Intimate woodwinds and real orchestral dynamics. [0:00-0:24] winding music box, whimsical piano waltz. [0:24-0:36] broken cadence, lonely viola. [0:36-1:12] playful bassoon chase, pizzicato strings, clockwork percussion. [1:12-1:24] staggered comic clarinet pauses. [1:24-1:36] breakneck string ostinato ending with three glockenspiel strikes and abrupt silence. [1:36-1:48] fragile solo celesta slowly builds. [1:48-2:00] luminous sweeping orchestral reprise, golden whale in flight. [2:00-2:12] tender piano reunion. [2:12-2:24] joyous Christmas waltz resolving to two taps and a delicate fading bell.'''

from director import key

def backup():
    return next(line.split('=',1)[1].strip().strip('\"\'') for line in (base.parent/'.env').read_text().splitlines() if line.startswith('RUNWARE_API_KEY2='))

def submit(task):
    try:
        return api(task),1
    except RuntimeError as exc:
        text=''.join(c for c in str(exc).lower() if c.isalpha())
        if not any(s in text for s in ('insufficientavailablebalance','insufficientbalance','insufficientfunds','insufficientcredit','notenoughcredit','notenoughbalance','balanceisinsufficient','lowbalance')):
            raise
        task={**task,'taskUUID':str(uuid.uuid4())}
        result=api(task,credential=backup())
        return {**result,'taskUUID':task['taskUUID']},2

def produce(i, use_backup=False):
    music=i==12
    name='score' if music else beats[i][0]
    dest=work/(name+('.mp3' if music else '.mp4'))
    receipt=work/(name+'.json')
    if dest.exists():return
    if receipt.exists():
        saved=json.loads(receipt.read_text());ident=saved['id'];slot=saved.get('slot',1);row={}
    else:
        ident=str(uuid.uuid4());task=dict(taskUUID=ident,deliveryMethod='async',includeCost=True)
        if music:task.update(taskType='audioInference',model='google:lyria@3-pro',positivePrompt=score)
        else:
            jpeg=base64.b64encode((folder/(name+'.jpg')).read_bytes()).decode()
            task.update(taskType='videoInference',model='bytedance:seedance@2.6',duration=12,settings={'audio':True},inputs={'frameImages':['data:image/jpeg;base64,'+jpeg]},positivePrompt=look+notes[i])
        row,slot=(api(task,credential=backup()),2) if use_backup else submit(task)
        ident=row.get('taskUUID',ident)
        receipt.write_text(json.dumps({'id':ident,'slot':slot}));print(name,'accepted',slot,flush=True)
    credential=key if slot==1 else backup()
    for _ in range(180):
        url=row.get('audioURL' if music else 'videoURL')
        if url:
            r=requests.get(url,timeout=180);r.raise_for_status();tmp=dest.with_suffix('.part');tmp.write_bytes(r.content)
            subprocess.run(['ffprobe','-v','error',tmp],check=True);tmp.replace(dest)
            receipt.write_text(json.dumps({'id':ident,'slot':slot,'cost':row.get('cost')}));print(name,'ready',row.get('cost'),flush=True);return
        if row.get('status') in ['failed','error']:raise RuntimeError(name+' failed')
        time.sleep(12)
        try:row=api(dict(taskType='getResponse',taskUUID=ident),credential=credential)
        except requests.RequestException:continue
    raise TimeoutError(name)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        jobs=[pool.submit(produce,i) for i in [0,12,*range(1,12)]]
        for j in concurrent.futures.as_completed(jobs):
            if j.exception():print(str(j.exception())[:320],flush=True)
    if any(j.exception() for j in jobs):raise SystemExit(1)
