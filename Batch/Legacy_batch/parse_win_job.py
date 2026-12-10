import struct, sys, os, glob, json

DOW=['Sun','Mon','Tue','Wed','Thu','Fri','Sat']
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
WHICHWEEK={1:'1st',2:'2nd',3:'3rd',4:'4th',5:'Last'}
TT={0:'ONCE',1:'DAILY',2:'WEEKLY',3:'MONTHLY_DATE',4:'MONTHLY_DOW',5:'ON_IDLE',6:'AT_SYSTEMSTART',7:'AT_LOGON'}
STATUS={0x00041300:'Ready (not running)',0x00041301:'Running',0x00041302:'Disabled',0x00041303:'Never run',0x00041304:'No more runs',0x00041305:'Not scheduled',0x00041306:'Terminated',0x00041307:'No valid triggers',0x00041308:'Event trigger'}

def rdstr(b,o):
    n=struct.unpack_from('<H',b,o)[0]; o+=2
    if n==0: return '',o
    s=b[o:o+n*2].decode('utf-16-le').rstrip('\x00')
    return s,o+n*2

def parse(path):
    b=open(path,'rb').read()
    r={'file':os.path.basename(path)}
    trig_off=struct.unpack_from('<H',b,0x16)[0]
    r['priority']=hex(struct.unpack_from('<I',b,0x20)[0])
    r['maxruntime_ms']=struct.unpack_from('<I',b,0x24)[0]
    r['exitcode']=hex(struct.unpack_from('<I',b,0x28)[0])
    st=struct.unpack_from('<I',b,0x2c)[0]
    r['status']=STATUS.get(st,hex(st))
    fl=struct.unpack_from('<I',b,0x30)[0]
    r['flags']=hex(fl)
    f=[]
    if fl&0x1: f.append('INTERACTIVE')
    if fl&0x2: f.append('DELETE_WHEN_DONE')
    if fl&0x4: f.append('DISABLED')
    if fl&0x10: f.append('START_ONLY_IF_IDLE')
    if fl&0x20: f.append('KILL_ON_IDLE_END')
    if fl&0x40: f.append('DONT_START_IF_ON_BATTERIES')
    if fl&0x80: f.append('KILL_IF_GOING_ON_BATTERIES')
    if fl&0x100: f.append('RUN_ONLY_IF_DOCKED')
    if fl&0x200: f.append('HIDDEN')
    if fl&0x400: f.append('RUN_IF_CONNECTED_TO_INTERNET')
    if fl&0x800: f.append('RESTART_ON_IDLE_RESUME')
    if fl&0x1000: f.append('SYSTEM_REQUIRED')
    if fl&0x2000: f.append('RUN_ONLY_IF_LOGGED_ON')
    r['flag_names']=f
    y,mo,dw,d,h,mi,s,ms=struct.unpack_from('<8H',b,0x34)
    r['last_run']=f'{y:04d}-{mo:02d}-{d:02d} {h:02d}:{mi:02d}:{s:02d}' if y else None
    o=0x44
    r['running_instances']=struct.unpack_from('<H',b,o)[0]; o+=2
    r['command'],o=rdstr(b,o)
    r['parameters'],o=rdstr(b,o)
    r['working_dir'],o=rdstr(b,o)
    r['author'],o=rdstr(b,o)
    r['comment'],o=rdstr(b,o)
    ud=struct.unpack_from('<H',b,o)[0]; o+=2+ud
    rd=struct.unpack_from('<H',b,o)[0]; o+=2+rd
    o=trig_off
    n=struct.unpack_from('<H',b,o)[0]; o+=2
    trigs=[]
    for i in range(n):
        if o+48>len(b): break
        t=b[o:o+48]; o+=48
        (sz,r1,by,bm,bd,ey,em,ed,sh,sm)=struct.unpack_from('<10H',t,0)
        dur,intv,tfl,tt=struct.unpack_from('<4I',t,0x14)
        s0,s1,s2=struct.unpack_from('<3H',t,0x24)
        tr={'type':TT.get(tt,tt),'start_time':f'{sh:02d}:{sm:02d}',
            'begin':f'{by:04d}-{bm:02d}-{bd:02d}',
            'end':(f'{ey:04d}-{em:02d}-{ed:02d}' if tfl&0x1 else None),
            'repeat_every_min':intv or None,'repeat_duration_min':dur or None,
            'disabled':bool(tfl&0x4)}
        if tt==1: tr['recur']=f'every {s0} day(s)'
        elif tt==2:
            days=[DOW[j] for j in range(7) if s1&(1<<j)]
            tr['recur']=f'every {s0} week(s) on {",".join(days)}'
        elif tt==3:
            mask=s0|(s1<<16)
            days=[str(j+1) for j in range(32) if mask&(1<<j)]
            mons=[MON[j] for j in range(12) if s2&(1<<j)]
            tr['recur']=f'day(s) {",".join(days)} of {"every month" if len(mons)==12 else ",".join(mons)}'
        elif tt==4:
            days=[DOW[j] for j in range(7) if s1&(1<<j)]
            mons=[MON[j] for j in range(12) if s2&(1<<j)]
            tr['recur']=f'{WHICHWEEK.get(s0,s0)} {",".join(days)} of {"every month" if len(mons)==12 else ",".join(mons)}'
        trigs.append(tr)
    r['triggers']=trigs
    return r

out=[]
for p in sorted(sys.argv[1:]):
    try: out.append(parse(p))
    except Exception as e: out.append({'file':os.path.basename(p),'error':str(e)})
print(json.dumps(out,ensure_ascii=False,indent=1))

# Usage: python3 parse_win_job.py "<dir>/*.job"  -> JSON on stdout
# Format: Windows Task Scheduler 1.0 binary .JOB ([MS-TSCH] 2.4)
