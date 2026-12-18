"""The Last Light: resumable Runware dailies. Never resubmit a saved task."""
import concurrent.futures, json, time, uuid, sys
from pathlib import Path
import requests

base = Path(__file__).resolve().parent
out = base/'dailies'
out.mkdir(exist_ok=True)
key = next(l.split('=',1)[1].strip().strip('\"\'') for l in (base.parent/'.env').read_text().splitlines() if l.startswith('RUNWARE_API_KEY='))
look = '''Original handcrafted theatrical puppet animation, giant practical miniatures photographed on anamorphic glass. Midnight in a snowbound alpine railway valley on Christmas Eve. Tactile wool, hammered brass, imperfect painted wood, deep petrol blue shadows, luminous amber fire, brilliant vermilion enamel. Fine snow drifting through hard shafts of light. Strong silhouettes, very physical momentum, readable cuts on action. The train is always a tiny bright red steam locomotive with one round amber headlamp running left to right. No people, no lettering, no graphics, no speech, no music. Synchronized location sound, close foley and big dynamic range. Fill 16:9. '''
shots = {
'Polaris': '''0-4s Plunge down through a spinning iron weather vane into a steep village. All the windows go dark in a wave up the hill until only a distant pinpoint pulses across a ravine. Transformer thuds, sudden hush. 4-8s Cut extreme macro on an observatory roof: a brass mechanical snowy owl snaps awake, iris clicks wide; three amber flashes reflected in its eye. 8-14s Low chase right behind the owl as it folds its wings and dives through the spokes of a stopped clocktower, nearly clips a swinging bell, banks hard above a buried railway. 14-18s Overhead locked wide: the owl sweeps its searchlight along hidden rails, revealing a path from a lone red steam engine to the dark town. A distant whistle answers.''',
'Prism': '''0-4s A train headlamp blasts into camera through fog, snow flying, racing towards a fork. Smash cut inside an antique mountain signal box. 4-9s Macro tracking along the incoming shaft of amber light striking a turning triangular crystal in a precise brass gimbal. Rainbow caustics rake the wall. Glass chimes. 9-13s Reverse angle. Two projected moving miniature shadows of trains follow different tracks on the wall; one plunges off a broken bridge, one takes a tunnel. 13-18s Crash zoom to the correct tunnel mouth as the beam swings right, a physical semaphore snaps down and the red engine hurtles into the tunnel in a cloud of steam. Heavy steel clank.''',
'Frost': '''0-4s Side dolly beside steel wheels tearing out of a tunnel. Suddenly track ends in midair. Whip out to a terrifying wide of a bottomless blue canyon. 4-9s Far below camera a gigantic brass spider crane punches a riveted ice pick into the cliff. On impact enormous translucent hexagonal ice crystals erupt in a chain across the gap. Deep cracking and resonant booms. 9-14s Fly inches above the racing crystal growth front, watch glittering icy arches knit into an impossible railway viaduct, directly ahead of pursuing wheels. 14-18s Static low angle beneath the new bridge as the little red locomotive roars across overhead, crystal dust rains gently onto lens like stars.''',
'Krampus': '''0-4s A violent avalanche breaks loose over the moving train. Long telephoto compression; a white wall consumes spruce trees one by one. 4-8s Hard cut to a huge shaggy black mountain goat with two tall curling ivory horns on a rock. Extreme close on its sideways pupil noticing a taut cable across the rails. All sound sucks out except its breath. 8-13s Side tracking at a sprint: the goat bounds down a rock ledge, leaps above the tracks in spectacular slow motion and hooks the cable on a horn. 13-18s Cable snaps with a twang, dropping a massive wooden avalanche shield into place just as the engine slips under it. White powder detonates across the lens.''',
'Claus': '''0-4s Blinding snow clears to reveal the locomotive sliding helplessly sideways on an icy bend, brakes shrieking and throwing orange sparks. A small brass lantern holding one glowing ember rolls loose. 4-9s Track at rail level as the lantern tumbles off the deck into empty space, spinning end over end, time slows. 9-13s Three tiny red wooden cargo gliders in formation streak under it; together they stretch a canvas sling that catches the lantern inches above the rocks. Cloth snaps. 13-18s Soaring crane shot behind the gliders as they bank together and deliver the glowing lantern through the open round window of the dark village clocktower. A soft landing on velvet.''',
'Aurora': '''0-5s Absolute quiet in an unlit clocktower. Extreme macro of a dying orange coal in a round brass lantern. A single spark floats up, reflected inside an antique glass movie projector lens. 5-9s Cut inside the projector as the spark ignites the arc lamp, sprockets hammer into motion and a strip of real translucent film races through the gate. 9-13s Ride the blazing projector beam out over the roofs. A colossal moving image of a golden whale swimming through green northern lights appears across the night sky. 13-18s Wide held from behind snow-covered chimneys: the luminous whale breaches overhead scattering golden particles. The village windows relight one after another beneath it, followed by a single small train whistle. End peacefully on the restored valley.'''
}

def api(task, *, credential=key):
    response=requests.post('https://api.runware.ai/v1',json=[task],headers={'Authorization':'Bearer '+credential},timeout=180)
    result=response.json()
    if result.get('errors'):
        raise RuntimeError([(e.get('code'),str(e.get('message')).replace(credential,'***')[:240]) for e in result['errors']])
    return (result.get('data') or [{}])[0]

def take(name):
    sound=name=='Overture'
    file=out/(name+('.mp3' if sound else '.mp4'))
    ticket=out/(name+'.json')
    if file.exists():return
    if ticket.exists():
        ident=json.loads(ticket.read_text())['id']; row={}
    else:
        ident=str(uuid.uuid4())
        task=dict(taskUUID=ident,includeCost=True,deliveryMethod='async')
        if sound:
            task.update(taskType='audioInference',model='google:lyria@3-pro',positivePrompt='''108 seconds instrumental original winter adventure film score. No vocals. 120 bpm. Three rising celesta notes are the main motif. [0:00-0:18] ominous low bass blackout, solo glass harmonica answering in darkness. [0:18-0:36] clockwork pizzicato and clattering snare, train rhythm accelerates. [0:36-0:54] vast soaring French horns and glistening strings building an ice bridge. [0:54-1:12] frantic galloping cellos and thunderous drums, abrupt rest then avalanche hit. [1:12-1:30] suspenseful suspended high notes blossom into heroic waltz. [1:30-1:48] near silence then euphoric orchestral reprise, great luminous final chord, single celesta echo.''')
        else:
            task.update(taskType='videoInference',model='bytedance:seedance@2.6',positivePrompt=look+shots[name],width=1280,height=720,duration=18,settings={'audio':True})
        row=api(task)
        ticket.write_text(json.dumps({'id':ident}))
        print(name,'submitted',row.get('status'),flush=True)
    for _ in range(180):
        url=row.get('audioURL' if sound else 'videoURL')
        if url:
            r=requests.get(url,timeout=150);r.raise_for_status();file.write_bytes(r.content)
            ticket.write_text(json.dumps({'id':ident,'cost':row.get('cost')}))
            print(name,'ready',row.get('cost'),len(r.content),flush=True);return
        if row.get('status') in ['failed','error']:raise RuntimeError(name+' failed')
        time.sleep(10)
        row=api(dict(taskType='getResponse',taskUUID=ident))
    raise TimeoutError(name)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs={pool.submit(take,name):name for name in sys.argv[1:] if name in [*shots,'Overture']}
        for job in concurrent.futures.as_completed(jobs):
            if job.exception():print(jobs[job],str(job.exception())[:320],flush=True);sys.exitcode=1
    if any(j.exception() for j in jobs):sys.exit(1)
