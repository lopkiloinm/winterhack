import numpy as np, soundfile as sf, subprocess as sp
from scipy.ndimage import maximum_filter1d, uniform_filter1d
sr=48000
v=np.zeros(128*sr)
for i in range(16):
    path=f'cue{i}.mp3';d=sf.info(path).duration
    a=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i',path,'-af',f'highpass=f=70,atempo={max(.94,d/7.46)}','-ac','1','-ar','48000','-f','f32le','-']),dtype='float32')
    a=np.tanh(a*.12/np.std(a));start=i*sr*8+int(.23*sr);v[start:start+len(a)]=a
music=np.frombuffer(sp.check_output(['ffmpeg','-loglevel','error','-i','cue16.mp3','-af',f'atempo={sf.info("cue16.mp3").duration/128},apad','-t','128','-ac','2','-ar','48000','-f','f32le','-']),dtype='float32').reshape(-1,2)
env=uniform_filter1d(np.minimum(1,maximum_filter1d(abs(v),sr//2)*6),sr//4)
level=(.105-.065*env)*np.minimum(1,np.arange(len(v))[::-1]/sr/1.5)
mix=music/np.std(music)*level[:,None]+v[:,None]*1.25
sf.write('public/mix.wav',np.tanh(mix)*.93,sr)
