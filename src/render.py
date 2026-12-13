"""Generate chapter negatives with checksummed, restartable H.264 splices."""
from core import *
import json,time,hashlib,argparse,datetime
from film import CHAPTERS,Film
from letters import srt,WORDS

FPSSTR=str(FPS)
CREDITS=("Original essay, programmed imagery and score by GPT in conversation with the project initiator. "
"Earth and space imagery from NASA, NASA Earth Observatory and NASA's Goddard Space Flight Center/SDO. "
"Audio includes VSCO 2 Community Edition by Versilian Studios. Source records in notes.")
def sha(file):
    with file.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json',
        '-show_entries','stream=index,codec_type,codec_name,width,height,r_frame_rate,nb_frames,duration,channels,sample_rate:format=duration',
        str(path)]))
def validate(filename,width,frames,audio=False):
    m=probe(filename); streams=m['streams']
    v=streams[0]; dur=float(v['duration'])
    if (v['width'],v['height'],int(v.get('nb_frames',0)),v['r_frame_rate'],v['codec_name'])!=(width,width*9//16,frames,f'{FPS}/1','h264') or abs(dur-frames/FPS)>.004:
        raise RuntimeError(str(m))
    if audio:
        if len(streams)!=2:raise ValueError(str(m))
        a=streams[1]
        if a['codec_name']!='aac' or a['channels']!=2 or int(a['sample_rate'])!=48000 or abs(float(a['duration'])-dur)>.023:
            raise RuntimeError(str(m))
    return m

def color_tags(p):
    st=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-select_streams','v:0',
        '-show_entries','stream=sample_aspect_ratio,color_range,color_space,color_primaries,color_transfer',
        '-of','json',str(p)]))['streams'][0]
    return (st.get('sample_aspect_ratio')=='1:1' and st.get('color_range')=='tv' and
            all(st.get(k)=='bt709' for k in ['color_space','color_primaries','color_transfer']))

def stream_hash(p,video):
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(p),'-map','0:v:0' if video else '0:a:0','-c','copy']
    # Compare every coded picture slice, excluding sequence parameter sets.
    if video:cmd+=['-bsf:v','filter_units=pass_types=1-5']
    return subprocess.check_output(cmd+['-f','hash','-hash','sha256','pipe:1']).strip()

def ensure_color(p):
    # Some builds omit primaries and transfer when gray is packed into 4:2:0.
    # Repackage in place without re-encoding the video or soundtrack.
    if color_tags(p):return
    path=TMP/(p.stem+'-Color.part.mp4')
    tag='h264_metadata=sample_aspect_ratio=1/1:video_full_range_flag=0:colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(p),'-map','0','-map_metadata','0',
                    '-c','copy','-bsf:v',tag,'-movflags','+faststart+write_colr',str(path)],check=True)
    a=probe(p);b=probe(path)
    if a!=b or not color_tags(path):raise ValueError(('Color check',a,b))
    for video in ((True,False) if any(r['codec_type']=='audio' for r in a['streams']) else (True,)):
        first=stream_hash(p,video)
        if first!=stream_hash(path,video) or len(first)!=71:
            raise ValueError('Media changed when specifying color')
    path.replace(p)
    print('Verified all media after colour tagging',p.name,flush=True)

def frame_key(a,z,config,media_hashes):
    names=['core.py','film.py','silver.py','letters.py','optics.c','negative.py']
    names+=['cosmos.py','exchange.py','answer.py']
    if a<10 or (a<144 and z>131) or (a<185 and z>179):names+=['light.py','shore.py']
    if z>18 and a<54:names+=['press.py']
    if a<102 and z>=54:names+=['choices.py','helix.py']
    if z>102:names+=['conclusion.py']
    if z>94 and a<107:names+=['dust.py']
    if z>135 and a<144:names+=['reflection.py']
    if z>189 and a<196:names+=['ripples.py','ripples.c']
    words=[r for r in WORDS if r[0]-14<z*FPS and r[1]+14>a*FPS]
    # The letterpress scene takes its individual sorts from the whole essay.
    if a==18:words=WORDS
    hashes=[sha(SRC/f) for f in names if (SRC/f).is_file()]
    data=[hashes,words,config,a,z,media_hashes,cv.__version__,np.__version__]
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

def material_key():
    files=[MEDIA/'stills'/'EarthNight.jpg']
    files+=[MEDIA/'motion'/(n+'.mp4') for n in ('EarthHorizon01','EarthSurface01','EarthClouds01','EarthClouds02','MoonOrbit01','SolarSurface01')]
    files+=[FONTS/s for s in ('msyh.ttc','simsun.ttc','simkai.ttf','STZHONGS.TTF')]
    return {p.name:sha(p) for p in sorted(files)}

def ff_encode(width,crf,preset,threads):
    return ['-c:v','libx264','-preset',preset,'-crf',str(crf),'-threads',str(threads),'-pix_fmt','yuv420p',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
            '-g','96','-keyint_min','20','-x264-params','aq-mode=3:aq-strength=0.82:ref=3:bframes=3',
            '-video_track_timescale','24000']
def encode_chapter(a,z,path,config,threads):
    width,crf,preset,clean=config
    tmp=path.with_suffix('.part.mp4')
    args=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-y','-f','rawvideo',
        '-pix_fmt','gray','-s',f'{width}x{width*9//16}','-framerate',FPSSTR,'-i','pipe:0','-an',
        '-filter_threads','1','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p']
    args+=ff_encode(width,crf,preset,threads)
    args+=[str(tmp)]
    film=Film(width,threads,clean)
    start=time.perf_counter();proc=subprocess.Popen(args,stdin=subprocess.PIPE)
    try:
        for frame in range(a*FPS,z*FPS):
            image=film.frame(frame)
            proc.stdin.write(image.data)
            if frame==a*FPS or (frame+1)%(FPS*2)==0:
                elapsed=time.perf_counter()-start
                print(f'  {frame+1:4d}/{z*FPS} frames   {elapsed:.1f}s   {(frame+1-a*FPS)/elapsed:.2f} fps',flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Cannot encode '+str(path))
    finally:
        film.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    validate(tmp,width,(z-a)*FPS)
    tmp.replace(path)
def mix_master(folder,paths,width,output,clean):
    manifest=folder/'Splices.txt'
    manifest.write_text(''.join("file '"+p.name+"'\n" for p in paths),encoding='ascii')
    audio=TMP/'Accord.wav'
    if not audio.is_file():raise FileNotFoundError('First run src/score.py')
    tmp=folder/'Master.part.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-nostdin','-loglevel','error','-y','-f','concat','-safe','1','-i',str(manifest),
        '-i',str(audio),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k',
        '-ar','48000','-metadata','title=当我说「我们」的时候','-metadata','artist=GPT',
        '-metadata','comment='+CREDITS,'-movflags','+faststart',str(tmp)],check=True)
    validate(tmp,width,FRAMES,True)
    ensure_color(tmp)
    tmp.replace(output)
    srt(OUT/'Essay.zh-CN.srt')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,default=1920,choices=(640,960,1280,1920,2560,3840))
    p.add_argument('--threads',type=int,default=4,choices=range(1,13))
    p.add_argument('--crf',type=int,default=15,choices=range(8,28))
    p.add_argument('--only',type=str,default='')
    p.add_argument('--preset',default='fast',choices=['veryfast','faster','fast','medium','slow'])
    p.add_argument('--clean',action='store_true')
    p.add_argument('--force',action='store_true')
    args=p.parse_args()
    width=args.width; stem='WhenISayWe-Silver'+{1920:'',3840:'-4K'}.get(width,'-'+str(width))
    if args.clean:stem+='-Clean'
    folder=TMP/stem;folder.mkdir(exist_ok=True);OUT.mkdir(exist_ok=True)
    paths=[];config=[width,args.crf,args.preset,args.clean]
    numbers=[int(n) for n in args.only.split(',')] if args.only else None
    if numbers and (max(numbers)>=len(CHAPTERS)-1 or min(numbers)<0):raise ValueError('Chapter index')
    media=material_key()
    for i,(a,z) in enumerate(zip(CHAPTERS,CHAPTERS[1:])):
        if numbers and i not in numbers:continue
        path=folder/f'Reel{i:02d}.mp4'
        paths.append(path)
        sig_path=path.with_suffix('.json')
        key=frame_key(a,z,config,media)
        state=json.loads(sig_path.read_text()) if sig_path.is_file() else {}
        if not args.force and state.get('key')==key and path.is_file() and sha(path)==state.get('sha256'):
            validate(path,width,(z-a)*FPS)
            print('Verified cache',path.name,flush=True)
            continue
        print('Exposing',i,f'[{a}, {z})',width,datetime.datetime.now().isoformat(),flush=True)
        encode_chapter(a,z,path,config,args.threads)
        sig_path.write_text(json.dumps(dict(key=key,sha256=sha(path))),encoding='utf8')
        import gc
        import sys
        for name in ('core','press','negative','history','cosmos','accord','voyage'):
            if name in sys.modules:
                for obj in vars(sys.modules[name]).values():
                    if isinstance(obj,functools._lru_cache_wrapper):obj.cache_clear()
        gc.collect()
    if not numbers:
        final=OUT/(stem+'.mp4')
        mix_master(folder,paths,width,final,args.clean)
        print('Verified',final,sha(final),flush=True)
if __name__=='__main__':main()
