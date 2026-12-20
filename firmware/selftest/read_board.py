"""Read a PocketLab R1 private test device. No flash access, no reset."""
import argparse, secrets, time
from pathlib import Path
from datetime import datetime
import serial
from serial.tools.list_ports import comports
def ports():
    return [p for p in comports() if (p.vid,p.pid)==(0x1209,1)
            and p.serial_number=='PLR1TEST01' and p.product=='PocketLab R1 SelfTest']
def capture(wait,count,monitor):
    limit=time.monotonic()+wait
    while not (devices:=ports()) and time.monotonic()<limit: time.sleep(.4)
    if len(devices)!=1: raise SystemExit(f'Expected one PocketLab R1 SelfTest, found {len(devices)}')
    p=devices[0]
    print(datetime.now().isoformat(timespec='seconds'),p.device,p.hwid,p.product,flush=True)
    crc=Path(__file__).with_name('selftest.bin').read_bytes()[0x1800:0x1804][::-1].hex().upper()
    with serial.Serial(p.device,115200,timeout=.3,write_timeout=1) as s:
        s.dtr=True
        time.sleep(.2)
        s.reset_input_buffer()
        last_ms=last_q=None
        for i in range(count):
            nonce=secrets.token_hex(4).upper()
            print('TX ?'+nonce,flush=True)
            s.write(('?'+nonce+'\n').encode())
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                line=s.readline().decode('ascii','replace').strip()
                if not line.startswith('PLR1/v1 '): continue
                print(line,flush=True)
                fields=dict(v.split('=',1) for v in line.split()[1:] if '=' in v)
                if fields.get('echo')!=nonce: continue
                q,ms=int(fields['q']),int(fields['ms'])
                if last_q is not None and ((q-last_q)&0xffffffff!=1 or not (0<(ms-last_ms)&0xffffffff<5000)):
                    raise SystemExit('Unexpected sequence number or uptime')
                last_ms,last_q=ms,q
                if fields.get('usb_cfg')!='1' or fields.get('xip_crc32')!=crc or fields.get('core')!='OK':
                    raise SystemExit('Review board report, firmware or core check failed')
                break
            else: raise SystemExit('Timed out waiting for fresh USB response')
            if i+1<count: time.sleep(.25)
        print(f'PASS {count}/{count} fresh USB queries, reported XIP CRC32 {crc} matches local firmware',flush=True)
        until=time.monotonic()+monitor
        while time.monotonic()<until:
            line=s.readline().decode('ascii','replace').strip()
            if line.startswith('PLR1/v1 '):print(line,flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--wait',type=float,default=5)
    ap.add_argument('--count',type=int,choices=range(1,101),default=3,metavar='1..100')
    ap.add_argument('--monitor',type=float,default=0)
    capture(**vars(ap.parse_args()))
