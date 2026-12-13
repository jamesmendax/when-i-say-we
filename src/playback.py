"""Light playback file with a new URL and an independently decodable frame every two seconds."""
from core import *
from render import validate,ensure_color,sha,CREDITS,color_tags
import json, argparse

def make(input_,output,threads=4):
    validate(input_,1920,FRAMES,True)
    tmp=TMP/'Play.part.mp4'
    if tmp.is_symlink() or output.is_symlink():raise ValueError(output)
    # Use the uncompressed stereo recording to avoid two consecutive AAC passes.
    audio=TMP/'Accord.wav'
    args=['ffmpeg','-v','error','-xerror','-nostdin','-y','-threads','2','-i',str(input_)]
    if audio.exists():args+=['-i',str(audio)]
    args+=['-map','0:v:0','-map','1:a:0' if audio.exists() else '0:a:0','-map_metadata','0',
           '-filter_threads','2','-vf','scale=1280:720:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv,format=yuv420p,setsar=1',
           '-c:v','libx264','-threads',str(threads),'-preset','veryfast','-crf','19','-profile:v','main','-level:v','3.1',
           '-g','48','-keyint_min','12','-maxrate','3200k','-bufsize','4500k','-bf','0','-refs','3','-pix_fmt','yuv420p',
           '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',
           '-force_key_frames','expr:gte(t,n_forced*2)','-video_track_timescale','24000',
           '-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(tmp)]
    subprocess.run(args,check=True)
    validate(tmp,1280,FRAMES,True)
    ensure_color(tmp)
    verify(tmp)
    tmp.replace(output)
    print('Ready',output.name,output.stat().st_size,sha(output),flush=True)

def verify(p):
    meta=validate(p,1280,FRAMES,True)
    assert color_tags(p)
    with p.open('rb') as f:
        data=f.read(2097152)
    assert 0<data.find(b'moov')<data.find(b'mdat')
    pkt=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
         '-show_entries','packet=pts,dts,flags:stream=has_b_frames,time_base','-of','json',str(p)]))
    assert pkt['streams'][0]==dict(has_b_frames=0,time_base='1/24000')
    frames=pkt['packets']
    assert len(frames)==FRAMES
    for i,frame in enumerate(frames):
        assert int(frame['pts'])==i*1000 and int(frame['dts'])==i*1000
        if i%48==0:assert 'K' in frame['flags']
    print('Verified timestamps and seeking',FRAMES,'pictures',flush=True)
    for t in (63,101,150,200):
        args=['ffmpeg','-nostdin','-v','error','-xerror','-ss',str(t),'-threads','2','-i',str(p),'-map','0:v',
              '-t','3','-vf','scale=320:180,format=gray','-filter_threads','1','-f','framemd5','-']
        hashes=[s.split(',')[-1].strip() for s in subprocess.check_output(args).decode().splitlines() if s and not s.startswith('#')]
        if len(hashes)!=72 or len(set(hashes))<71:raise RuntimeError((t,len(hashes),len(set(hashes))))
        print('Verified',t,'to',t+3,len(set(hashes)),'distinct images',flush=True)
    return meta

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--verify-only',action='store_true')
    ap.add_argument('--threads',default=4,type=int)
    opts=ap.parse_args()
    dest=OUT/'WhenISayWe-Silver-Play.mp4'
    if opts.verify_only:verify(dest)
    else:make(OUT/'WhenISayWe-Silver.mp4',dest,opts.threads)
    from check import audit
    audit(dest)
