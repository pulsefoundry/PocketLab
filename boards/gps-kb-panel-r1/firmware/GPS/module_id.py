"""PocketLab module descriptor v1. Generates local files; no hardware writes."""
from pathlib import Path
import struct,zlib,json,argparse

def encode(kind,serial=''):
 if kind not in ('kb','gps'):raise ValueError('unknown module type')
 serial=serial.encode('ascii')
 if len(serial)>16:raise ValueError('serial is at most 16 ASCII bytes')
 b=bytearray([255]*256);b[:4]=b'PLM1';b[4:8]=bytes([1,1 if kind=='kb' else 2,1,0])
 struct.pack_into('<IHHII',b,8,9 if kind=='kb' else 6,200,100,9600 if kind=='gps' else 0,1000000 if kind=='kb' else 0)
 b[24:40]=('PocketLab-'+kind.upper()).encode().ljust(16,b'\0');b[40:56]=serial.ljust(16,b'\0')
 struct.pack_into('<I',b,252,zlib.crc32(b[:252]));return bytes(b)

def decode(b):
 if len(b)!=256 or b[:4]!=b'PLM1' or b[4]!=1 or b[5] not in (1,2):raise ValueError('invalid descriptor header')
 if struct.unpack_from('<I',b,252)[0]!=zlib.crc32(b[:252]):raise ValueError('descriptor CRC mismatch')
 flags,current,i2c,baud,spi=struct.unpack_from('<IHHII',b,8)
 return dict(kind={1:'kb',2:'gps'}[b[5]],hw_major=b[6],hw_minor=b[7],flags=flags,max_input_mA=current,i2c_kHz=i2c,uart_baud=baud,spi_default_Hz=spi,name=b[24:40].split(b'\0')[0].decode('ascii'),serial=b[40:56].split(b'\0')[0].decode('ascii'),crc32=f'{zlib.crc32(b[:252]):08x}')

def selftest():
 for kind in ('kb','gps'):
  b=encode(kind,'TEST-001');assert len(b)==256 and decode(b)['kind']==kind and decode(b)['serial']=='TEST-001'
  for i in (0,4,5,8,24,55,251,252,255):
   bad=bytearray(b);bad[i]^=1
   try:decode(bad)
   except ValueError:pass
   else:raise AssertionError('Corruption accepted')
 return 'PASS: both descriptors round-trip; 18 corruptions rejected'

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kind',choices=['kb','gps']);p.add_argument('--serial',default='');p.add_argument('--out',type=Path);p.add_argument('--read',type=Path);p.add_argument('--selftest',action='store_true');a=p.parse_args()
 if a.selftest:print(selftest())
 elif a.read:print(json.dumps(decode(a.read.read_bytes()),indent=2))
 elif a.kind and a.out:a.out.write_bytes(encode(a.kind,a.serial));print(json.dumps(decode(a.out.read_bytes()),indent=2))
 else:p.error('use --selftest, --read FILE, or --kind TYPE --out FILE')
