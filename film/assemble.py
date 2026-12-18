"""Combine the twelve completed Seedance scenes and score, then publish atomically."""
import json
from animate import work, folder, beats
from finish import lettering, probe, run


def assemble():
    parts=[]
    for name,_,_ in beats:
        src=work/(name+'.mp4')
        info=probe(src)
        assert 11.8 <= float(info['format']['duration']) <= 12.2, name
        assert any(s['codec_type']=='audio' for s in info['streams']),name
        part=work/(name+'.mov')
        run('-i',src,'-vf','fps=24,scale=1280:720,setsar=1,tpad=stop_mode=clone:stop_duration=0.3',
            '-af','loudnorm=I=-20:TP=-4:LRA=12,afade=t=in:d=0.08,afade=t=out:st=11.82:d=0.18,apad',
            '-t','12','-c:v','libx264','-preset','fast','-crf','14','-pix_fmt','yuv420p','-c:a','pcm_s16le','-ar','48000','-ac','2',part)
        parts.append(f"file '{part.name}'\nduration 12\n")
        print(name,'conformed',flush=True)
    listing=work/'reel.txt';listing.write_text(''.join(parts))
    score=work/'score.mp3'
    tempo=float(probe(score)['format']['duration'])/147
    temp=work/'final.mp4'
    run('-f','concat','-safe','1','-i',listing,'-i',score,'-loop','1','-framerate','24','-i',lettering('The Last Light','A Northstar Christmas'),
        '-filter_complex',
        '[0:v]fade=t=in:d=0.45,fade=t=out:st=143:d=1,tpad=stop_mode=clone:stop_duration=4[film];'
        '[2:v]format=rgba,fade=t=in:st=144:d=0.8:alpha=1,fade=t=out:st=146.8:d=1:alpha=1[title];'
        '[film][title]overlay=shortest=1[v];'
        f'[1:a]atempo={tempo},loudnorm=I=-22:TP=-4:LRA=14,aresample=48000,afade=t=in:d=0.5,afade=t=out:st=144:d=3,apad[score];'
        '[0:a][score]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.92:latency=1[a]',
        '-map','[v]','-map','[a]','-t','148','-c:v','libx264','-crf','16','-preset','fast','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',temp)
    info=probe(temp)
    assert abs(float(info['format']['duration'])-148)<0.15
    run('-xerror','-i',temp,'-f','null','-')
    temp.replace(folder/'TheLastLight.mp4')
    page=folder/'index.html';html=page.read_text()
    if 'TheLastLight.mp4' not in html:
        page.write_text(html.replace('</header>', '''</header><video controls playsinline preload="metadata" poster="10-the-whale.jpg" style="display:block;width:100%;aspect-ratio:16/9;background:black" src="TheLastLight.mp4"></video><p><a href="TheLastLight.mp4" download>Download the film</a></p>''',1))
    print('Ready',info['format']['duration'],'cost',sum(json.loads(f.read_text()).get('cost') or 0 for f in work.glob('*.json')))

if __name__=='__main__':assemble()
