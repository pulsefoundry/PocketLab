"""Offline review of this R1 run, including the raw serial exchanges."""
from pathlib import Path
import zlib,struct
root=Path(__file__).resolve().parent
image=(root/'selftest.bin').read_bytes()
n=struct.unpack_from('<I',image,0x1014)[0]
crc=f'{zlib.crc32(image[0x3000:0x3000+n]):08X}'
assert crc==image[0x1800:0x1804][::-1].hex().upper()
events=[]
sent=[]
prev={}
previous_time=-1
frames=0
for name in ('serial','keys','keys2','keys3'):
    pending=None
    for line in (root/'evidence'/(name+'.txt')).read_text().splitlines():
        if line.startswith('TX ?'):
            assert pending is None
            pending=line[4:]
            assert len(pending)==8 and pending not in sent
            sent.append(pending)
        if not line.startswith('PLR1/v1 '): continue
        frames+=1
        d=dict(x.split('=',1) for x in line.split()[1:])
        assert int(d['ms'])>=previous_time
        previous_time=int(d['ms'])
        assert d['xip_crc32']==crc and d['xip']==d['core']=='OK'
        assert d['dlm16k_err']==d['axi16k_err']==d['usb_err']==d['chords']=='0'
        assert d['usb_cfg']=='1' and d['cpu_MHz']=='500'
        assert d['SCL_SDA_A,B,UI']=='11,11,11'
        assert d['DETn_AB']=='11' and d['FAULTn']==d['SD_DETn']=='1'
        if pending is not None and pending==d['echo']:
            assert int(d['q'])==len(sent)
            pending=None
        if d['keys']!=prev.get('keys'):
            events.append((int(d['ms']),int(d['keys'],16)))
        prev=d
    assert pending is None
assert len(sent)==24 and prev['seen']=='F' and prev['keys']=='0'
assert prev['K1,K2,K3,BOOT']=='2,1,1,1'
assert [k for _,k in events]==[0,1,0,2,0,4,0,1,0,8,0]
print(f'PASS {frames} reports, {len(sent)} unique requests echoed, last ms={previous_time}, CPU0 ~500 MHz, XIP CRC32 {crc}')
print('PASS 16 KiB DLM + 16 KiB AXI scratch tests, USB errors 0, idle DETn_AB=11 FAULTn=1 SD_DETn=1 SCL/SDA=11,11,11')
for (down,k),(up,released) in zip(events[1::2],events[2::2]):
    name={1:'K1',2:'K2',4:'K3',8:'BOOT'}[k]
    print(f'{name:4s} down at {down} ms, released by {up} ms')
print('PASS keys=0 seen=F. Skipped TF data, modules, power board and LCD.')
