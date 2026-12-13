"""Preserve compressed pictures outside approved changes at both print sizes.
Run the normal renderer instead for a new edit or when the previous film is absent.
"""
from core import *
from render import validate,sha,ensure_color,probe,ff_encode,CREDITS,stream_hash,frame_key,material_key
from film import Film
import json, argparse, time, gc, hashlib

PRINTS={
    1920:('','5944afe13dc13fcc96d6e9b0ffff7cf5283ce59521e359be0afda53e263ccb44',
          [[20,306],[929,1025],[1488,1656],[1872,2312],[3144,3456],[4104,4512]]),
    3840:('-4K','3c1bd159f09a5ae9c390392db237e32f53d9af99d71dcf60c7c6a57c6792fbac',
          [[27,305],[929,1025],[1487,1645],[1872,2312],[3144,3456],[4104,4512]])
}
def setup(width,threads):
    global STAGE,PLACEMENT,ORIGINAL,DIGEST,WIDTH,SUFFIX,THREADS
    WIDTH=width;THREADS=threads
    SUFFIX,DIGEST,PLACEMENT=PRINTS[WIDTH]
    STAGE=TMP/('Retouch'+str(WIDTH))
    ORIGINAL=OUT/('WhenISayWe-Refined'+SUFFIX+'.mp4')
setup(1920,4)

def plan():
    rows=[];up=0
    for a,z in PLACEMENT:
        if up<a:rows.append((up,a,False))
        rows.append((a,z,True))
        up=z
    if up<FRAMES:rows.append((up,FRAMES,False))
    return rows

@functools.lru_cache(maxsize=1)
def inputs():
    return material_key()
def record(a,z,replaced):
    key=frame_key(a//FPS,(z+FPS-1)//FPS,[WIDTH,16,'fast',False],inputs()) if replaced else DIGEST
    return dict(first=a,last_exclusive=z,width=WIDTH,from_source=replaced,key=key,threads=THREADS if replaced else 0)
def verify(a,z,replaced):
    path=piece(a,z);memo=path.with_suffix('.json')
    if not path.is_file() or not memo.is_file():return False
    item=json.loads(memo.read_text())
    return item.get('record')==record(a,z,replaced) and item.get('file')==sha(path)
def render_piece(a,z,replaced):
    if verify(a,z,replaced):
        print('Verified cache',WIDTH,a,z,flush=True)
        return
    before=record(a,z,replaced)
    (change if replaced else original)(a,z)
    after=record(a,z,replaced)
    if before!=after:raise ValueError('Inputs changed')
    path=piece(a,z)
    path.with_suffix('.json').write_text(json.dumps(dict(record=after,file=sha(path))),encoding='utf8')
    gc.collect()

def piece(a,z):
    if a>=z:raise ValueError((a,z))
    return STAGE/f'Print-{WIDTH}-{a:04d}-{z:04d}.mp4'

def original(a,z):
    dest=piece(a,z)
    staging=dest.with_suffix('.part.mp4')
    cmd=['ffmpeg','-v','error','-nostdin','-y','-ss',str(a/FPS),'-i',str(ORIGINAL),
        '-map','0:v:0','-an','-frames:v',str(z-a),'-map_metadata','-1','-c:v','copy',
        '-video_track_timescale','24000',str(staging)]
    subprocess.run(cmd,check=True)
    validate(staging,WIDTH,z-a)
    staging.replace(dest)
    print('Unmodified',a,z,flush=True)

def change(a,z):
    dest=piece(a,z)
    staging=dest.with_suffix('.part.mp4')
    cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','gray',
          '-s',f'{WIDTH}x{WIDTH*9//16}','-framerate','24','-i','pipe:0','-an','-filter_threads','1',
          '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p']
    cmd+=ff_encode(WIDTH,16,'fast',THREADS)+[str(staging)]
    c=Film(WIDTH,THREADS)
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    start=time.perf_counter()
    try:
        for i in range(a,z):
            proc.stdin.write(c.frame(i).data)
            if i==a or (i-a)%48==47:
                print('Progress',a,i+1,z,round(time.perf_counter()-start,1),flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encode')
    finally:
        c.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
    validate(staging,WIDTH,z-a)
    ensure_color(staging)
    staging.replace(dest)
    print('Retouched',a,z,sha(dest),flush=True)

def assemble():
    for a,z,state in plan():
        if not verify(a,z,state):raise ValueError(('Invalid section',a,z))
    paths=[];focus=0
    for a,z in PLACEMENT:
        if focus<a:paths.append(piece(focus,a))
        paths.append(piece(a,z))
        focus=z
    if focus<FRAMES:paths.append(piece(focus,FRAMES))
    staging=STAGE/f'Silver-{WIDTH}.part.mp4'
    manifest=STAGE/'Splices.txt'
    manifest.write_text(''.join("file '"+p.name+"'\n" for p in paths),encoding='ascii')
    args=['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','1','-i',str(manifest),
          '-i',str(TMP/'Accord.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac',
          '-b:a','320k','-ar','48000','-map_metadata','-1','-metadata','artist=GPT',
          '-metadata','title=当我说「我们」的时候','-metadata','comment='+CREDITS,
          '-video_track_timescale','24000','-movflags','+faststart',str(staging)]
    subprocess.run(args,check=True)
    validate(staging,WIDTH,FRAMES,True)
    ensure_color(staging)
    # Test frame order and every timestamp, including both sides of each edit.
    check=['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts,dts','-of','json',str(staging)]
    pkt=json.loads(subprocess.check_output(check))['packets']
    assert sorted(int(k['pts']) for k in pkt)==[i*1000 for i in range(FRAMES)]
    assert [int(k['dts']) for k in pkt]==[(i-2)*1000 for i in range(FRAMES)]
    dest=OUT/('WhenISayWe-Silver'+SUFFIX+'.mp4')
    staging.replace(dest)
    print('Ready',dest,sha(dest),flush=True)

def run():
    p=argparse.ArgumentParser()
    p.add_argument('--width',type=int,choices=(1920,3840),default=1920)
    p.add_argument('--threads',type=int,choices=range(1,13),default=5)
    p.add_argument('tasks',nargs='*',default=['all'])
    args=p.parse_args()
    setup(args.width,args.threads)
    if STAGE.is_symlink() or STAGE.resolve().parent!=TMP or STAGE.resolve()!=STAGE:raise ValueError(STAGE)
    STAGE.mkdir(exist_ok=True)
    if any(x.is_symlink() or x.resolve()!=x for x in STAGE.iterdir()):raise ValueError('Linked path')
    if not ORIGINAL.is_file() or sha(ORIGINAL)!=DIGEST:raise ValueError('The previous print is missing or has changed')
    validate(ORIGINAL,WIDTH,FRAMES,True)
    check=['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts,flags','-of','json',str(ORIGINAL)]
    keys={int(x['pts'])//1000 for x in json.loads(subprocess.check_output(check))['packets'] if 'K' in x['flags']}
    if any(a not in keys for a,_,_ in plan()):raise ValueError('Invalid splice boundary')
    for command in args.tasks:
        if command in ('all','original'):
            for a,z,changed in plan():
                if not changed:render_piece(a,z,False)
            if command=='all':
                for a,z in PLACEMENT:render_piece(a,z,True)
                assemble()
        elif command=='finish':assemble()
        else:render_piece(*PLACEMENT[int(command)],True)
if __name__=='__main__':run()
