"""Run from film/: generate reference-locked Northstar storyboard stills."""
import base64, concurrent.futures, io, json, uuid
from PIL import Image
from christmas import model, style, base, folder, api, requests
from animate import backup

out=base/'out'/'factory'
out.mkdir(exist_ok=True)
product='The hero product is a squat gingerbread cottage with scalloped white icing roof, round green wreath on a cherry red door, two glowing square windows and a striped candy cane chimney.'
sets=[
('', '', [
'Opening frame. Photoreal orbital vista. Full spherical Earth centered against velvet black stars, Arctic at top, Europe at night traced with fine gold city lights. One tiny streaking gold comet and a thin luminous turquoise aurora. Majestic negative space.',
'Orbital camera hurtling closer towards the Arctic. A tiny old red wooden cargo sleigh stacked with presents nearly grazes the lens foreground, brass runners and a curling contrail of gold sparks against the huge curved blue earth.',
'First-person plunge straight down through towering moonlit volumetric clouds, glimmer of emerald aurora through the central vortex, fine warm golden sleigh trail spiralling into depth, dramatic speed streaks on the edges.',
'Macro snow crystals hurtle past lens as we burst through blowing snow. A pinprick amber valley of factories just visible below through a hole in the storm clouds.']),
('', 'North Pole Victorian factory valley, midnight emerald aurora, terracotta brick, brass conduits, jade roofs piled high with snow.',[
'Low skimming drone shot over ridge, astonishment of scale, enormous steam powered toymaking city extends to horizon, dozens of airships and illuminated switchback railways.',
'Production map hero overhead oblique aerial wide. EXACTLY six main large distinct workshops evenly spaced in two rows of three. Top left brass clock tower, top center observatory dome, top right violet glass cinema. Lower right timber foundry, lower center golden soundstage, lower left black inspection hall. Glowing golden conveyor snakes between buildings. Show all six roofs and open snowy ground. No words or labels.',
'Low heroic angle underneath ornate iron entry arch, star-shaped brass crest, pneumatic pipes crossing high overhead carry a red envelope. Carved doors opening onto a breathtaking luminous moving assembly line.']),
('', product+' Holly is an adult baker with deep brown skin, curly dark hair in a bun, cream shirt, cinnamon apron, tiny gold star earrings. Cozy teal storefront with amber windows.',[
'Wide exterior across cobbled snowy street, Holly at her bakery window displaying her signature gingerbread house, empty pavement contrasts with blurred customers queuing across the street. Frame her face and the house clearly.',
'Inside the warm bakery closeup Holly piping a last curl of white icing, her reflection looking longingly out at distant customers.',
'Over the shoulder shot Holly photographing the finished gingerbread cottage with her phone on a flour-dusted counter, laptop nearby.',
'Macro behind laptop, a red paper envelope sealed by gold star magically folds itself out of glowing particles above the keys, Holly astonished in background.',
'Rocket tracking shot red envelope with gold star seal streaking down snowy streets towards a brass mail chute under a Christmas garland.']),
('Claus','Control room of brass clockwork, miniature factory models and emerald switches.',[
'Low 24mm wide shot. Claus catches a flying red letter sealed with a gold star in one paw while checking his pocket watch.',
'Overhead closeup fox paws unfold order into neat row of illustrated production cards, first card shows gingerbread cottage.',
'Macro five gold budget tokens roll along five channels of a brass allocation engine, fox reflected in polished edge.',
'Profile shot Claus pulls a huge lever, red envelope flies right onto conveyor as six workshop lights come alive.']),
('Polaris','Market intelligence observatory under open starry dome, deep navy and brass.',[
'Polaris hangs upside down from the brass telescope inspecting the incoming red envelope. Comedic medium closeup.',
'High angle miniature bakery storefronts popping up from an intricate clockwork street map, owl watching.',
'Fast dive with Polaris through a cloud of illustrated review slips, snowy feathers and curling pages in foreground.',
'Close on owl holding customer photograph of adult hands building a gingerbread cottage together; a paper airplane made of research notes launches toward screen right.']),
('Prism','Circular violet screening room with film reels, floating luminous film strips.',[
'Prism catches incoming white paper airplane between translucent wings silhouetted by projector beams.',
'Wide behind moth, crescent of three cinema screens each showing a different finished gingerbread cottage commercial.',
'Macro a single eye behind turquoise spectacles examines individual frames in a hanging film strip through a loupe.',
'Over shoulder close drawing on blue paper, sequential white chalk sketches of biscuit walls flying together, moth begins rolling the blueprint.']),
('Frost','Industrial carpentry foundry of timber, copper boilers and icing machinery. '+product,[
'Frost unrolls a blue architectural plan on a messy wooden drafting table, looking determined.',
'Extreme closeup miniature mechanical brass arm extrudes intricate white icing onto a biscuit wall.',
'Profile of Frost studying a hovering luminous cyan wireframe gingerbread cottage rotating over its blueprint.',
'Low angle miniature crane lowers a candy cane chimney onto the finished edible model, beaver carefully guiding it.',
'Frost places a single gumdrop with tweezers, oblivious that his big paddle tail knocks over a row of tiny buildings behind him.']),
('Aurora','Immense theatrical film soundstage with rows of tungsten spotlights, velvet and brass. '+product,[
'Wide symmetrical shot of the absurdly tiny firefly perched on an enormous directors chair with a tiny megaphone.',
'Camera at biscuit height racing through swirling icing and gingerbread panels suspended from fine wires as Aurora directs the action.',
'Firefly conducts a miniature clockwork orchestra made of self-playing violins, piano and glockenspiel, sweeping scarf trailing in air.',
'Topdown view of firefly cutting and joining physical film strips showing snowy landscape followed by cake; sound reels turn beside her.',
'Macro portrait of Aurora pushing a gold film canister to screen right on conveyor, scarf caught in gust, mock offended expression.']),
('Krampus','Stern dark private quality control cinema, oxblood velvet armchairs, cool silver projection beam.',[
'Krampus alone in vast symmetrical empty screening room, gold film tin arriving through slot by his chair.',
'Macro dry disapproving goat face lifting his spectacles, snowy landscape reflected in each lens.',
'Over shoulder view of empty snowfield on cinema screen. Goat holds a photo of the gingerbread house that is missing from the movie.',
'Extreme action closeup huge red rubber stamp slamming a red X onto the first three frames of an illustrated snowfield strip. No letters.',
'Krampus yanks the reverse lever; single faulty snowfield filmstrip races back to left along red-lit conveyor.']),
('','Christmas factory feedback loop.',[
'Wide cutaway factory looking down a golden conveyor, a single red glowing film tin races in reverse, bright red return rail against gold machinery.',
'Aurora the firefly swaps a three-frame snow scene for a closeup gingerbread biscuit in the film splicer, other completed reels untouched.',
'Krampus the goat gives an almost imperceptible smile watching flying biscuits on screen, green approval lamp turns on beside him.',
'Claus the fox ties a gold ribbon around a beautiful red gift box emerging from the wrapping machine.']),
('',product+' Premium festive food commercial with edible macro detail, amber kitchen bokeh, no elves.',[
'Spectacular macro, one star shaped gingerbread biscuit flying directly into the lens trailing sugar dust, a vortex of hundreds of biscuits behind it.',
'Wide high-speed food photography: gingerbread walls, peppermints and icing ribbons assemble a tiny gingerbread village in midair above a wooden kitchen table.',
'Intimate macro shot of a small hand placing one final red gumdrop on the house roof, larger hand gently guiding it, rack focus to grinning family.',
'Wide warm Christmas kitchen. Family gathering around the finished glowing gingerbread cottage at a table, laughing together. Hero product foreground, negative space to left.']),
('','',[
'Holly the baker smiles in her empty shop looking at an open red gift box and laptop showing a golden gingerbread cottage commercial.',
'Comedic wide. Claus the fox calmly adjusts his tie as a mountain of hundreds of red envelopes pours into the brass production control room from pneumatic tubes.',
'Closing frame. Earth suspended in a dark star field. Thin turquoise aurora surrounding one tiny golden light at the North Pole, golden sleigh contrail departing.'])]

# New cast has separate outputs so a resumed run cannot use retired character frames.
for n, (role, setting, frames) in enumerate(sets):
    for j, text in enumerate(frames):
        for before, after in [('fox paws','elf hands'),('one paw','one hand'),('paws','hands'),('snowy feathers','paper slips'),('between translucent wings','in both hands'),('paddle tail','tool belt'),('fox','elf'),('owl','elf'),('moth','elf'),('goat','elf'),('beaver','elf'),('firefly','elf')]:
            text=text.replace(before,after)
        frames[j]=text

def ref(path):return 'data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode()
def file(s,k):
    prefix='elf-' if 4<=s<=10 or (s,k)==(12,2) else ''
    return out/f'{prefix}{s:02}-{k:02}.jpg'

def create(pair):
    s,k=pair;dest=file(s,k)
    if dest.exists():return
    elf,context,frames=sets[s-1]
    if s==10:elf=['','Aurora','Krampus','Claus'][k-1]
    if s==12 and k==2:elf='Claus'
    refs=[]
    if elf:refs.append(out/'elves'/(elf+'.jpg'))
    if (s in (7,8,11) or (s==3 and k>1) or (s,k)==(12,1)):refs.append(file(3,1))
    if s==2 and k!=2:refs.append(file(2,2))
    if s==1 and k==4:refs.append(file(2,2))
    if (s==1 and k==2) or (s,k)==(12,3):refs.append(file(1,1))
    if 4<=s<=9 and k>1:refs.append(file(s,1))
    prompt=style+' A single cinematic 16:9 frame, not a collage. Match reference design and materials but recompose for this shot. Only include the characters explicitly requested. '+context
    if elf:prompt+=f' The first reference is a turnaround of ONE adult humanoid Christmas elf named {elf}; preserve exact human face, pointed ears, hat, costume and proportions. Show this elf only once. No animal features. '
    task=dict(taskType='imageInference',taskUUID=str(uuid.uuid4()),includeCost=True,model=model,width=1344,height=756,positivePrompt=prompt+' '+frames[k-1])
    if refs:task['inputs']={'referenceImages':[ref(p) for p in refs]}
    row=api(task,credential=backup());r=requests.get(row['imageURL'],timeout=100);r.raise_for_status()
    image=Image.open(io.BytesIO(r.content)).convert('RGB');tmp=dest.with_suffix('.part');image.save(tmp,'JPEG',quality=97);tmp.replace(dest)
    dest.with_suffix('.json').write_text(json.dumps(dict(cost=row.get('cost'),id=row.get('imageUUID'),model=model,prompt=task['positivePrompt'])))
    print(dest.name,row.get('cost'),flush=True)

if __name__=='__main__':
    keys=[(1,1),(2,2),(3,1)]+[(s,1) for s in range(4,10)]
    shots=[(s,k) for s,(_,_,frames) in enumerate(sets,1) for k in range(1,len(frames)+1)]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for group in (keys[:3],keys[3:],[p for p in shots if p not in keys]):
            list(pool.map(create,group))
