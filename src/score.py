"""A continuous very quiet arrangement made with the original bowed recordings."""
import functools, pathlib, subprocess, os
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'assets' / 'audio'
SCRATCH = ROOT / 'scratch'
RATE = 48000
DURATION = 204
NOTES = (40,43,47,50,53,57,60,64)
FF = ['ffmpeg','-v','error','-nostdin']

# Each entry sustains through a sentence or a change of image. The two parts
# never rearticulate together. All numbers are absolute seconds or MIDI notes.
FOUNDATION = [
    (-2.1, 9.45,52), (5.78,16.93,55), (13.4,24.16,50),
    (20.75,31.25,47), (27.9,37.46,48), (33.89,44.68,43),
    (41.81,51.1,50), (47.95,58.71,52), (55.48,65.57,48),
    (61.91,71.55,45), (68.21,78.95,50), (75.32,85.36,43),
    (81.82,92.11,47), (88.62,98.49,52), (94.99,105.2,55),
    (101.65,112.64,50), (109.33,119.53,47), (116.07,126.11,52),
    (122.51,132.64,48), (129.1,139.31,45), (135.82,146.24,52),
    (142.84,153.15,50), (149.82,160.64,43), (157.5,167.39,48),
    (163.92,174.12,45), (170.58,180.91,50), (177.62,187.58,52),
    (184.18,194.56,55), (191.03,201.1,50), (197.61,207.6,43)
]
UPPER = [
    (2.85,12.4,59), (8.85,19.04,62), (15.71,26.25,57),
    (23.24,33.49,55), (30.05,40.41,52), (37.15,47.78,57),
    (44.4,55.05,62), (51.94,62.23,59), (58.94,69.16,55),
    (65.73,76.18,57), (72.85,83.21,62), (79.92,90.7,59),
    (87.34,97.55,55), (94.17,104.16,62), (100.73,110.32,57),
    (107.22,117.74,54), (114.36,124.72,59), (121.41,131.66,55),
    (128.46,138.73,60), (135.31,145.76,59), (142.36,152.78,57),
    (149.52,159.83,55), (156.46,166.37,60), (162.99,173.43,57),
    (170.28,180.45,62), (177.11,187.24,59), (184.16,194.13,62),
    (190.85,201.35,57), (197.99,207.78,55)
]

def frames(s):return round(s*RATE)
def ease(x):return np.sin(np.clip(x,0.,1.)*(np.pi*.5))**2
def db(n):return 10.0**(n/20.)

@functools.lru_cache(None)
def recorded(n):
    path=SOURCE/f'Cello{n}.flac'
    data=subprocess.check_output(FF+['-i',str(path),'-ar',str(RATE),'-ac','2','-f','f32le','pipe:1'])
    return np.frombuffer(data,'<f4').reshape(-1,2)

def take(note,duration,part,index):
    # Play the intact centre of one long, soft bow, then cross into the
    # next one. A second section on the same pitch has its own bow phase.
    root=min(NOTES,key=lambda k:abs(k-note))
    raw=recorded(root)
    at=.35+.13*np.sin(4.11*index+part)
    end=len(raw)/RATE-.76-.18*np.cos(5.74*index+3.1*part)
    ratio=2**((note-root+.016*np.sin(7.89*index+.74*part))/12.)
    x=np.arange(frames(at),frames(end),ratio)
    old=np.arange(len(raw))
    a=np.stack([np.interp(x,old,ch) for ch in raw.T],axis=1).astype(np.float32)
    n=frames(duration)
    # One sample almost always covers the gesture. Where a longer sustain
    # is required, overlap two movements of the same bow under the soft tail.
    dest=np.zeros((n,2),'f')
    length=min(len(a),n)
    if n>length:
        ext=n-length
        assert ext<length
        weight=ease(np.arange(length-ext,dtype='f')/(length-ext))
        dest[:ext]=a[:ext]
        dest[ext:length]=a[ext:]*np.sqrt(1.-weight[:,None])+a[:-ext]*np.sqrt(weight[:,None])
        dest[length:]=a[-ext:]
    else:dest[:]=a[:length]
    # Muted bow colour. Keep the wooden body, soften the high harmonics and
    # reject low-frequency handling noise before matching gains.
    f=np.fft.rfftfreq(n,1/RATE)
    shelf=.116+.884/(1+(f/(690 if part==0 else 845))**3.6)
    shelf*=1./(1+(f/2450)**6)
    shelf*=ease((f-68.)/58.)
    for channel in range(2):
        dest[:,channel]=np.fft.irfft(np.fft.rfft(dest[:,channel])*shelf,n)
    # A running 1.5-second RMS window corrects the larger recording swells.
    width=frames(.75)
    c=np.pad(np.mean(dest**2,axis=1),(width,width),mode='reflect')
    m=np.cumsum(c,dtype=np.float64)
    r=np.sqrt(np.maximum((m[width*2:]-m[:-width*2])/(2*width),1e-10))
    gain=np.clip((np.mean(r)/r)**.60,.59,1.83)
    dest*=gain[:,None]
    return dest/np.sqrt(np.mean(dest**2))

def voice(events,part):
    out=np.zeros((frames(DURATION),2),'f')
    for k,(t0,t1,note) in enumerate(events):
        tone=take(note,t1-t0,part,k)
        old=events[k-1][1] if k else (t0+4.4)
        after=events[k+1][0] if k+1<len(events) else t1-4.6
        ramp=np.arange(len(tone),dtype='f')/RATE
        env=ease(ramp/(old-t0))*ease((t1-t0-ramp)/(t1-after))
        env=np.sqrt(env)
        start,stop=max(0,frames(t0)),min(len(out),frames(t1))
        section=slice(start-frames(t0),stop-frames(t0))
        pan=(-.185,.211)[part]+.069*np.sin(k*1.685)
        rel=(1.,.536)[part]*(1.-.175*(note>=60))
        out[start:stop]+=tone[section]*env[section,None]*np.sqrt([1.-pan,1.+pan])*rel
    return out

def mix():
    strings=voice(FOUNDATION,0)+voice(UPPER,1)
    # Soft stereo diffusion with no audible repeats or independent background.
    y=strings*.82
    for k,(delay,level) in enumerate(((.042,.125),(.076,.094),(.124,.085),(.212,.075),(.344,.068),(.534,.051),(.831,.044),(1.17,.028),(1.68,.016),(2.26,.009))):
        d=frames(delay)
        y[d:]+=strings[:-d,::-1 if k%2 else 1]*level
    del strings
    # Leave room while the viewer encounters a first-person admission,
    # the other person's exact answer, and the rewritten last question.
    knots=[
        (0,-3),(5,-1.3),(11,0),(15,-2.2),(19,0.),(25,1.15),(30,-4.2),(34,-3.7),
        (39,-2.9),(43,-3.7),(50,-.6),(57,.36),(63,-.2),(68,-2.6),(77,.7),
        (84,-1.95),(90,-1.4),(95,1.46),(100,1.81),(105,-2.),(109,-5.81),
        (114,-.36),(119,-3.82),(124,-2.8),(132,-.35),(137,-1.7),(142,-5.85),
        (150,-4.46),(153,-3.1),(158,-6.17),(163,-2.21),(170,-1.72),(176,-3.2),
        (182,-.07),(189,.31),(193,-1.14),(196,-3.4),(200,-6.8),(204,-14.)]
    for (x0,v0),(x1,v1) in zip(knots,knots[1:]):
        a,b=frames(x0),frames(x1)
        v=v0+(v1-v0)*ease(np.arange(b-a,dtype='f')/(b-a))
        y[a:b]*=db(v-35.1)[:,None]
    n=frames(2.95)
    y[:n]*=ease(np.arange(n,dtype='f')/n)[:,None]
    n=frames(4.35)
    y[-n:]*=ease(np.arange(n,dtype='f')[::-1]/n)[:,None]
    return y

if __name__=='__main__':
    for p in (SCRATCH,SCRATCH/'Accord.wav',SCRATCH/'Underlay.part.wav'):
        if p.is_symlink():raise ValueError(p)
    SCRATCH.mkdir(exist_ok=True)
    for k in ('TMP','TEMP','TMPDIR'):os.environ[k]=str(SCRATCH)
    y=mix()
    assert np.isfinite(y).all() and np.max(abs(y))<.38
    temp=SCRATCH/'Underlay.part.wav'
    subprocess.run(FF+['-y','-ar',str(RATE),'-ac','2','-f','f32le','-i','pipe:0',
        '-map_metadata','-1','-c:a','pcm_s24le',str(temp)],
        input=y.astype('<f4',copy=False).tobytes(),check=True)
    temp.replace(SCRATCH/'Accord.wav')
    print('Samples per channel',len(y),'Peak',round(20*np.log10(np.max(abs(y))),2))
