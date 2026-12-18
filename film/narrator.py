from director import api, out, uuid, requests, concurrent

lines = {
 'Polaris':'On Christmas Eve, every light in the valley went out. Except one.',
 'Prism':'Two tracks. One chance. Look closely at the shadows.',
 'Frost':'The bridge was gone. The river, however, was still there.',
 'Krampus':'Everybody heard the avalanche. Only one saw the wire.',
 'Claus':'A light that small needs more than one pair of wings.',
 'Aurora':'They thought they were saving a little light. They were saving opening night.'
}

def voice(name):
    path=out/(name+'-vo.mp3')
    if path.exists():return
    r=api(dict(taskType='audioInference',model='google:gemini@3.8-flash-tts',taskUUID=str(uuid.uuid4()),includeCost=True,speech={'voice':'Orus','text':lines[name]}))
    a=requests.get(r['audioURL'],timeout=60);a.raise_for_status();path.write_bytes(a.content)
    print(name,r.get('cost'),flush=True)

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(voice,lines))
