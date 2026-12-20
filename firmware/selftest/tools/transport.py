"""PocketLab R1, Boot ROM Open on macOS. USB ISP framing follows tfx2001/hpm_isp 0.5.0."""
import ctypes as ct
import os,struct,subprocess
from ctypes import c_int as I,c_void_p as P,c_size_t as Size,c_ushort as U,c_wchar_p as W
from pathlib import Path
VID,PID=0x34b7,0x0007
XPI=0x10000
BASE=0x80000000
def ensure(check,details):
    if not check: raise RuntimeError(details)
def pack(*a): return struct.pack('<'+'I'*len(a), *a)
def words(data): return struct.unpack('<'+'I'*(len(data)//4),data)
class Rom:
    def __init__(self):
        paths=['/opt/homebrew/opt/hidapi/lib/libhidapi.dylib','/usr/local/lib/libhidapi.dylib']
        lib=ct.CDLL(next(s for s in paths if os.path.isfile(s)))
        self.h=lib
        for f,ret,args in [('hid_init',I,[]),('hid_darwin_set_open_exclusive',None,[I]),('hid_open',P,[U,U,W]),('hid_close',None,[P]),('hid_get_product_string',I,[P,P,Size]),('hid_get_manufacturer_string',I,[P,P,Size]),('hid_error',W,[P]),('hid_write',I,[P,P,Size]),('hid_read_timeout',I,[P,P,Size,I])]:
            fn=getattr(lib,f);fn.argtypes=args;fn.restype=ret
        matches=subprocess.check_output(['hidutil','list','--matching','{"VendorID":13495,"ProductID":7}'],text=True)
        ensure(matches.count('Boot ROM Open')==1,'Need exactly one HPM6P00 Boot ROM Open (34b7:0007)')
        ensure(lib.hid_init()==0,'hid_init')
        lib.hid_darwin_set_open_exclusive(0)
        self.d=lib.hid_open(VID,PID,None)
        ensure(self.d,'HID device not open')
        for get,name in [(lib.hid_get_product_string,'Boot ROM Open'),(lib.hid_get_manufacturer_string,'HPMICRO Semiconductor Co., Ltd')]:
            buf=ct.create_unicode_buffer(256)
            ensure(get(self.d,buf,256)==0 and buf.value==name,'unexpected USB target')
        self.trace=os.getenv('HPM_TRACE')=='1'
    def close(self):
        if self.d:self.h.hid_close(self.d);self.d=None
    def __enter__(self):return self
    def __exit__(self,*args):self.close()
    def send(self,buf):
        if self.trace: print('tx',len(buf),buf[:26].hex(),flush=True)
        n=self.h.hid_write(self.d,buf,len(buf))
        ensure(n==len(buf),('write',n,self.h.hid_error(self.d)))
    def receive(self):
        b=ct.create_string_buffer(516)
        n=self.h.hid_read_timeout(self.d,b,516,5000)
        if self.trace:print('rx',n,b.raw[:36].hex(),flush=True)
        ensure(n>=4,('HID receive',n,self.h.hid_error(self.d)))
        d,t,length=struct.unpack_from('<BBH',b)
        ensure(d==2 and length<=n-4,('bad report',n,d,t,length))
        return t,b.raw[4:4+length]
    def payload(self,cmd,args=(),kind=0,body=b''):
        pkt=bytes([cmd,len(args),kind,0])+pack(*args)+body
        ensure(len(pkt)<=512,'oversize')
        self.send((struct.pack('<BBH',1,0xa5,len(pkt))+pkt).ljust(516,b'\0'))
        t,data=self.receive()
        ensure(t in (0xa1,0xa3),f'NAK {t:#x}')
        return t
    def response(self):
        t,data=self.receive()
        ensure(t==0xa5 and len(data)>=4,('bad data',t,len(data)))
        self.send(bytes([1,0xa1,0,0]))
        return data
    def query(self,prop):
        self.payload(1,[prop])
        return self.response()
    def check(self,cmd):
        reply=self.response()
        ensure(len(reply)>=8 and reply[0]==cmd and reply[2]==2 and reply[4:8]==bytes(4),('ROM failed',cmd,reply[:24].hex()))
        return reply[8:]
    def _write(self,addr,mem,data):
        ensure((mem==0 and addr==0x200 and data==NOR_CFG) or (mem==XPI and BASE+0x400<=addr<BASE+0x8000 and addr+len(data)<=BASE+0x8000), 'unexpected write range')
        ack=self.payload(4,[addr,len(data),mem],body=data[:496])
        for i in range(496,len(data),508):
            if ack==0xa3: break
            ack=self.payload(4,kind=1,body=data[i:i+508])
        self.check(4)
    def _read(self,addr,mem,size):
        self.payload(5,[addr,size,mem])
        self.check(5)
        buf=bytearray()
        while len(buf)<size:
            data=self.response()
            ensure(len(data)>4 and data[0]==5 and data[2]==1 and len(data)-4<=size-len(buf),('bad read packet',data[:10].hex()))
            buf.extend(data[4:])
        return bytes(buf)
    def config(self):
        self._write(0x200,0,NOR_CFG)
        ensure(self._read(0x200,0,len(NOR_CFG))==NOR_CFG,'RAM parameter read mismatch')
        self.payload(3,[XPI,0x200],kind=2)
        self.check(3)
    def read(self,offset,size):
        ensure(0<=offset and 0<size<=0x100000-offset,'flash range')
        return self._read(BASE+offset,XPI,size)
NOR_CFG=pack(0xfcf90002,5,0x1000)
