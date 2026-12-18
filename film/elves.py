from factory import api, backup, requests, model, out, style, Image, io, uuid, json, concurrent, ref
from PIL import ImageDraw, ImageFont

elves=out/'elves';elves.mkdir(exist_ok=True)
cast={
'Claus':('Producer','A tall, slender middle aged male Christmas elf with warm tawny skin, sharp cheekbones, swept copper hair and a meticulously curled red moustache. Structured emerald velvet railway coat with tiny gold buttons, red pointed felt conductor cap with watch-chain tassel. Brass pocket watch in hand. Dry amused expression.'),
'Polaris':('Market research','A lanky elderly female Christmas elf with deep brown skin, high cheekbones, a snowy white coiled bun, midnight blue pointed cap with gold star, star-embroidered navy capelet, slim navy trousers, messenger satchel, folding brass spyglass. Keen raised eyebrow.'),
'Prism':('Video analysis','A petite adult female Christmas elf with warm olive skin, short blunt black bob with a lilac streak, angular turquoise glasses, violet pointed stocking cap and lavender pleated workshop smock. Holds one strip of perforated film up to a jeweler loupe. Laser focused.'),
'Frost':('Creative engineering','A broad stocky adult male Christmas elf with rosy freckled cheeks, wide square nose, ginger beard in two short braids, powder blue pointed knit hat, leather apron over rolled blue sleeves. Pencil behind ear, wooden hand plane. Proud grin.'),
'Aurora':('Film production','A short adult female Christmas elf with dark brown skin, bright expressive eyes, springy black curls in two puffs, mustard yellow pointed hat, golden corduroy overalls, long cranberry red scarf and a little directors megaphone. Confident playful grin.'),
'Krampus':('Quality control','An elderly thin male Christmas elf, pale lined angular face, thick silver eyebrows and long pointed white goatee. Low half-moon reading glasses, long drooping charcoal pointed hat and oxblood velvet waistcoat. Red pencil and enormous red approval stamp. Severe deadpan frown.')}

def generate(name):
    path=elves/(name+'.jpg')
    if path.exists():return
    prompt=style+'Original North Pole workshop character turnaround. One adult HUMANOID Christmas elf with a human face, HUMAN NOSE, human hands, two long pointed ears projecting sideways and curled cobbler boots. No animals, no horns, no wings, no tails, no fur, no antennae. '+cast[name][1]+' Warm unmarked ivory studio cyclorama, even diffuse portrait light. Three views of exactly the SAME elf: full body facing forward at left, full body profile in middle, expressive large close-up three quarter face on right. Keep both boots and full hat in frame. No labels.'
    task=dict(taskType='imageInference',taskUUID=str(uuid.uuid4()),model=model,includeCost=True,width=1344,height=756,positivePrompt=prompt)
    if name!='Claus':
        task['inputs']={'referenceImages':[ref(elves/'Claus.jpg')]}
        task['positivePrompt']+=' Reference is for medium, species, proportions and layout ONLY. Replace the referenced performer and costume entirely with the described elf.'
    row=api(task,credential=backup());res=requests.get(row['imageURL'],timeout=90);res.raise_for_status()
    im=Image.open(io.BytesIO(res.content)).convert('RGB');im.save(path,quality=97)
    path.with_suffix('.json').write_text(json.dumps({'id':row.get('imageUUID'),'cost':row.get('cost'),'model':model}))
    print(name,row.get('cost'),flush=True)

def sheets():
    generate('Claus')
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(generate,list(cast)[1:]))
    im=Image.new('RGB',(1680,1602),'#112325');d=ImageDraw.Draw(im);font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',32)
    for i,(name,(job,_)) in enumerate(cast.items()):
        x=i%2*840;y=i//2*534
        im.paste(Image.open(elves/(name+'.jpg')).resize((840,472),Image.Resampling.LANCZOS),(x,y));d.text((x+24,y+485),f'{i+1:02}  {name}   /   {job}',font=font,fill='#ffe5bd')
    im.save(elves/'cast.jpg',quality=95)
if __name__=='__main__':sheets()
