"""Generate The Last Light character masters, then reference-conditioned storyboard frames."""
import base64, concurrent.futures, io, json, uuid
from PIL import Image, ImageDraw, ImageFont
from director import api, base, requests

folder=base/'out'/'Christmas'
folder.mkdir(parents=True,exist_ok=True)
model='google:gemini-nano-banana@3'
style='''An original Christmas stop-motion feature photographed on a real miniature set. Tangible handmade needle-felt puppets with slightly unruly wool fibers, tiny glass bead eyes with precise eyelids, hand carved noses, little articulated paws and visible blanket stitching. Bold asymmetrical silhouettes and specific acting, never generic mascot poses. Old-world alpine Christmas, faded painted tin, brass, worn velvet and real snow. Restrained 35mm print grain. No text, logos, watermarks, typography or frames. '''
cast={
'Aurora':('Film director','A very small round golden firefly, female, warm brown face, tiny glowing amber abdomen like a Christmas bulb, two fine curling black antennae, two transparent mica wings, oversized cranberry-red knitted scarf trailing twice her height. Carries a miniature black hand-cranked movie projector with twin brass reels. Impulsive, eager for applause, tilts her whole body when listening.'),
'Polaris':('Researcher','A tall skinny snowy owl with uneven tufts, heart-shaped white face, one raised eyebrow, navy blue postal cape with a single embroidered gold north star, tiny brass folding spyglass and brown mail satchel. Lanky bookish detective who peers upside down when curious.'),
'Prism':('Footage analyst','A delicate pale lilac luna moth, huge triangular violet wings with one silver eye spot each, feathery antennae and angular turquoise jeweler spectacles. Carries a single magnifying loupe and a short strip of perforated celluloid. An obsessive observer, holds film to the light.'),
'Frost':('Model maker','A stocky cinnamon brown beaver with two prominent front teeth, massive crosshatched paddle tail, powder-blue ribbed watch cap and battered tan leather carpenters apron. Pencil behind ear, tiny wooden hand plane. Immensely proud of delicate work made with enormous paws.'),
'Krampus':('Creative critic','A short grizzled charcoal alpine goat with two enormous curled ivory horns, one chipped tip, long silver chin tuft, maroon velvet waistcoat. Thick expressive brows, severe squint, carries red grease pencil tucked behind ear. Fights hard not to giggle.'),
'Claus':('Producer','A rangy russet red fox with long white tipped brush tail, white muzzle, forest green wool conductors coat, tilted red railway cap, round brass pocket watch on a chain and little baton. Brisk, theatrical conductor who can get a whole room moving with one paw.')}

beats=[
('01-two-taps','Aurora','Christmas Eve. Inside a miniature cinema booth. Extreme closeup: a large elderly human hand in a moss cardigan gently taps the top of the tiny projector twice. Aurora beside it looks up at him with delighted recognition. Gold light bursts through dust; evergreen boughs and candle bokeh behind.'),
('02-last-show','Aurora','Over the shoulder of Aurora and the back of an elderly silver-haired man in moss cardigan, looking through booth window. Below, a crowd in wool coats in a snow-covered Alpine village Christmas market laugh at a giant black and white home movie of a dog stealing a roast projected on a white wall. Aurora watches the audience, not the movie. A glowing outdoor Christmas tree.'),
('03-the-break','Aurora','Intimate macro insert, dark booth after the show. Foreground an old human hand holds a torn strip of photographic celluloid with large repeated black and white frames of a little girl throwing a handmade golden cardboard whale upward. On the other side, in focus, Aurora stares through it. A splinter of projector light catches the jagged torn edge. Snow outside.'),
('04-the-search','Polaris','High angle action shot in a vast cramped attic of stacked film tins and hanging paper stars. Polaris dives upside down through a collapsing cascade of tins and triumphantly hooks a tiny handmade gold cardboard whale with crooked red stitched tail from a box of old Christmas ornaments. Candlelight, flying dust.'),
('05-the-clue','Prism','Extreme closeup of Prism examining a strip of black and white home movie against a frost rimmed window. A magnified frame reveals a smiling little girl with a golden cardboard whale with a tail hanging crooked by a red thread. The same red stitch is reflected in her turquoise glasses. Rack focus composition.'),
('06-the-build','Frost','Low angle in a lamplit carpenter workshop. Frost braces his huge tail against the table while delicately carving a rib for an exquisite little translucent golden whale puppet from bent wood and gold tissue, hanging on red threads. Paper curls scatter like snow. Fir sprigs and faded candy canes.'),
('07-perfect','Krampus Aurora','Close two shot in miniature projection booth. Krampus, the stern goat, compares a perfectly smooth golden whale puppet in his left hoof with a battered golden cardboard whale with a floppy tail sewn on crooked with RED YARN in his right. The tiny firefly Aurora is gesturing proudly towards the perfect one. Goat looks deeply unconvinced. Comedy in their eyes.'),
('08-cue','Claus Frost Prism','Dynamic wide tracking shot along a busy rooftop Christmas theatre in a blizzard. Claus the fox balanced on ridge raises his baton to cue the moth holding a faceted glass lens and the beaver pulling a spool of red thread. Brass optical apparatus points into snow. Copper roof tiles, black firs, moonlit snow, sense of imminent disaster.'),
('09-light','Aurora Krampus','An unlit little antique movie projector on a snow covered roof, the bulb broken. In extreme close-up Aurora has crawled into the empty lamp housing, cupping her glowing amber tail, straining to shine. Krampus the goat shelters her from the blizzard with both hooves. A bright shaft emerges into snow. Tender, not frightening.'),
('10-the-whale','Aurora','Ultimate wide reveal looking over the shoulder of a silver-haired elderly man in moss green cardigan and a tiny firefly with a cranberry scarf perched on his shoulder. Above a snowy Alpine village at midnight on Christmas Eve an ENORMOUS luminous translucent golden handmade whale puppet with a crooked tail sewn on by a single thick strand of red yarn swims across the dark sky through a green aurora. Windows and a Christmas tree light up far below. Breathtaking scale.'),
('11-the-return','Aurora','Interior doorway of the projection booth at Christmas. A smiling adult woman with dark curly hair, old red knitted mittens holding a battered little cardboard gold whale with a crooked red stitched tail, snow on her shoulders, taps twice on the door. A silver-haired old man in a moss cardigan foreground seen from behind turns in surprise. Tiny Aurora on his shoulder. Amber hall light against cool blue window.'),
('12-family','Aurora Krampus Claus Polaris Frost Prism','Intimate final group photograph on Christmas morning at the foot of a decorated fir tree. Six distinct animal puppets clustered affectionately, one of each only: tiny glowing firefly in red scarf at center, goat laughing, fox, snowy owl, brown beaver, lavender moth. The beaver has a crooked golden cardboard whale on its head. Candid imperfect photograph, huge joy. No humans.')]

def render(name,prompt,refs=()):
    path=folder/(name+'.jpg')
    if path.exists():return
    task=dict(taskType='imageInference',taskUUID=str(uuid.uuid4()),model=model,width=1344,height=756,positivePrompt=style+prompt,includeCost=True)
    if refs:
        task['inputs']={'referenceImages':['data:image/jpeg;base64,'+base64.b64encode((folder/(ref+'.jpg')).read_bytes()).decode() for ref in refs]}
    row=api(task)
    response=requests.get(row['imageURL'],timeout=90);response.raise_for_status()
    image=Image.open(io.BytesIO(response.content)).convert('RGB')
    image.save(path,quality=97)
    path.with_suffix('.json').write_text(json.dumps(dict(model=model,cost=row.get('cost'),id=row.get('imageUUID'),refs=refs)))
    print(name,image.size,row.get('cost'),flush=True)

def portrait(name):
    render(name,'Character design reference on plain warm parchment cyclorama. SAME puppet shown three times side by side: left a large full-body front three-quarter hero pose including all feet and props; middle a smaller full body side view; right a large expressive head portrait. Even softbox illumination for continuity. '+cast[name][1])

def frame(beat):
    name,refs,action=beat
    render(name,'One cinematic frame, NOT a turnaround or split screen. Each reference sheet shows ONE recurring puppet from different angles. Use exactly one instance of each, retaining face, fabric, proportions and costume. '+action,refs.split())

def grid(name,items):
    w,h=672,378
    canvas=Image.new('RGB',(2*w,((len(items)+1)//2)*(h+56)),'#10171a');draw=ImageDraw.Draw(canvas)
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',29)
    for i,(file,label) in enumerate(items):
        x,y=i%2*w,i//2*(h+56)
        canvas.paste(Image.open(folder/(file+'.jpg')).resize((w,h),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+18,y+h+10),label,font=font,fill='#ffe4b1')
    canvas.save(folder/(name+'.jpg'),quality=94)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(pool.map(portrait,cast))
        grid('Cast',[(n,n+'   /   '+v[0]) for n,v in cast.items()])
        list(pool.map(frame,beats))
        grid('Story',[(n,n.replace('-',' ').title()+'   /   '+r.split()[0]) for n,r,_ in beats])
