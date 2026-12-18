from kokoro_onnx import Kokoro
import soundfile as sf
import numpy as np
from pathlib import Path
from scipy.signal import resample_poly

lines = [
'One company. Seven days. A hundred and fourteen headlines. Which one changes what you build tomorrow?',
'This is Rival Watcher. A competitive intelligence desk you can hire, one agent at a time.',
'Here’s a real scan. Type Open A I. Behind that single request, three Fetch dot A I agents go to work.',
'Scout collected eighty four headlines from Google News, and thirty from Hacker News. Every result carries a link.',
'Filter looks for repeated links and overlapping headlines. In this run, a hundred and fourteen results became a hundred and seven groups.',
'Look at story three. Two outlets reported on Skydive. You can open both reports, right from the evidence pane.',
'Why sixty two points? Seventeen for recency. Thirty five for the launch. Ten for another outlet.',
'That score tells you where to look first. It doesn’t tell you what’s true. That’s why the sources stay attached.',
'Editor turns the top five stories into a brief. Each suggested check goes to a team that can act on it.',
'For a product lead, that means a concrete test. Can the new release handle the workflow your customers ask for most?',
'Building an agent of your own? Skip the dashboard. Send a company name with the word JSON, over Fetch chat.',
'Get structured results back. Read the score. Route the story by category. Keep the original link in your own report.',
'Already have a writer? Just use Scout. Need ranked evidence? Ask Filter. Want the whole workflow? Call Editor.',
'No paid news key. No model subscription. Test all three with the same company, and inspect the results yourself.',
'Your next move could be buried in a hundred headlines. Give your agent a way to find it.',
'Rival Watcher. Start with Scout. Ask it to watch your toughest competitor.'
]
root=Path('../.studio')
k=Kokoro(str(root/'kokoro-v1.0.onnx'), str(root/'voices-v1.0.bin'))
v=np.zeros(128*24000)
for i,line in enumerate(lines):
    audio,sr=k.create(line,voice='am_fenrir',speed=.95)
    audio=resample_poly(audio,104,100)
    audio=audio[:np.flatnonzero(abs(audio)>.008)[-1]+1500]
    if len(audio)>7.35*sr:
        audio,_=k.create(line,voice='am_fenrir',speed=.95*len(audio)/(7.1*sr))
    print(i,len(audio)/sr,flush=True)
    assert len(audio)<7.65*sr
    start=int((8*i+.3)*sr)
    v[start:start+len(audio)]=audio
sf.write('voice.wav',v,24000)
