"""Exercise the built RV32 binary in Unicorn with a small host + MMIO model.
No analog PHY, DMA timing, or real downstream circuitry is simulated."""
from pathlib import Path
import struct, zlib
from unicorn import (Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_MEM_READ,
                     UC_HOOK_MEM_WRITE, UC_PROT_READ, UC_PROT_EXEC)
from unicorn.riscv_const import UC_RISCV_REG_PC
img=Path(__file__).with_name('selftest.bin').read_bytes()
assert len(img)==0x8000 and struct.unpack_from('<4I',img,0x400)==(0xfcf90002,5,0x1000,0)
assert struct.unpack_from('<BBHIHBBHH',img,0x1000)==(191,16,144,0,0,0,1,0,0)
off,n,flags,_,addr,_,entry,_=struct.unpack_from('<8I',img,0x1010)
assert flags==0 and 0<n<=0x5000 and 0x80001000+off==addr==entry==0x80003000
assert zlib.crc32(img[0x3000:0x3000+n])==struct.unpack_from('<I',img,0x1800)[0]
USB=0xf1420000
DMA=0x01200000
def test(fault=False):
    cpu=Uc(UC_ARCH_RISCV,UC_MODE_RISCV32)
    cpu.mem_map(0x80000000,len(img),UC_PROT_READ|UC_PROT_EXEC)
    cpu.mem_write(0x80000000,img)
    if fault: cpu.mem_write(0x80001800,bytes(4))
    cpu.mem_map(0x200000,0x20000)
    cpu.mem_map(DMA,0x40000)
    for p in [0xf00d0000,0xf00d8000,0xf4040000,0xe6000000,0xf0040000,0xf4000000,0xf4001000,USB]:
        cpu.mem_map(p,4096)
    def set32(a,v): cpu.mem_write(a,struct.pack('<I',v&0xffffffff))
    def get32(a): return struct.unpack('<I',cpu.mem_read(a,4))[0]
    # Skip only the vendor cache CSR: Unicorn has neither it nor a data cache.
    assert get32(entry+8)==0x7ca17073
    cpu.emu_start(entry,entry+8,count=4)
    assert cpu.reg_read(UC_RISCV_REG_PC)==entry+8
    set32(0xf0040034,32)
    uart=bytearray()
    transfers=[]
    frames=[]
    leds=[]
    start=0
    tick=0
    done=setup=sts=0
    control=-1
    pending_rx=None
    started=False
    injected=False
    # bmRequestType, request, wValue, wIndex, wLength
    requests=[(128,6,256,0,8),(0,5,7,0,0),(128,6,256,0,18),
        (128,6,512,0,9),(128,6,512,0,67),(128,6,770,0x409,255),
        (0,9,1,0,0),(33,32,0,0,7),(161,33,0,0,7),(33,34,3,0,0)]
    def rd(uc,access,a,s,v,user):
        nonlocal tick,done,setup,sts,control,pending_rx,injected,start
        if a==0xe6000000:
            tick+=1
            set32(a,0xfff00000+tick*24000)
            if not start and len(uart) and uart.endswith(b'\r\n'): start=tick
            ms=tick-start
            pressed=0
            for i in range(4):
                if 200+150*i<=ms<270+150*i: pressed=1<<i
            if 130<=ms<138: pressed=1
            if 900<=ms<980: pressed=3
            set32(0xf00d0000,0xc0000|((pressed&8)>>1))
            set32(0xf00d0010,0x3000)
            set32(0xf00d0020,0x2c0000)
            set32(0xf00d0030,0x700|((~pressed&7)<<3))
            if start and ms>=2450: uc.emu_stop()
        elif a==USB+0x144:
            if started and not sts and not done and not setup:
                if control+1<len(requests):
                    control+=1
                    uc.mem_write(DMA+40,struct.pack('<BBHHH',*requests[control]))
                    setup=1
                elif not injected and pending_rx and tick-start>110:
                    uc.mem_write(pending_rx,b'?1234ABCD')
                    set32(DMA+2048+32*4+4,55<<16)
                    pending_rx=None
                    done|=4
                    injected=True
            set32(a,sts)
        elif a==USB+0x1bc: set32(a,done)
        elif a==USB+0x1ac: set32(a,setup)
        elif a==USB+0x140: set32(a,get32(a)&~2)
        elif a in (USB+0x1b0,USB+0x1b4): set32(a,0)
        elif a==USB+0x224: set32(a,0 if fault else 0x80000000)
    inputs={0:{2,18,19},1:{12,13},2:{18,19,21},3:{3,4,5,8,9,10}}
    cleared=set()
    outputs=set()
    allowed={32*bank+i for bank,bits in inputs.items() for i in bits}
    muxed={}
    def wr(uc,access,a,s,v,user):
        nonlocal done,setup,sts,started,pending_rx
        assert s==4
        if 0xf00d0100<=a<0xf00d0300:
            if a>=0xf00d0200 and (a&15)==8:
                bank=(a-0xf00d0208)//16
                assert v in {1<<i for i in inputs[bank]}
                cleared.add(bank*32+v.bit_length()-1)
            else:
                assert a in (0xf00d0104,0xf00d0108,0xf00d0204) and v==512,hex(a)
                outputs.add(9)
            if start and a in (0xf00d0104,0xf00d0108):
                leds.append((tick-start,a==0xf00d0104))
        if 0xf4040000<=a<0xf4041000:
            pin=(a-0xf4040000)//8
            assert pin in allowed|{0,9,96,97}
            if pin in allowed: assert pin in cleared
            if not a&4:
                assert v=={0:2,96:256,97:256}.get(pin,0)
                muxed[pin]=v
        if a==0xf0040020 and get32(0xf004002c)==3: uart.append(v)
        if a==USB+0x140 and v&1 and not started:
            started=True
            sts=64
        if a==USB+0x144: sts&=~v
        if a==USB+0x1bc: done&=~v
        if a==USB+0x1ac: setup&=~v
        if a==USB+0x1b0:
            ix={1:0,65536:1,4:4,262144:5}[v]
            td=get32(DMA+64*ix+8)
            assert td==DMA+2048+32*ix and get32(td)==1
            token=get32(td+4)
            assert token&65535==0x8080
            length=token>>16
            p=get32(td+8)
            assert DMA<=p<=p+length<=DMA+4096
            if ix==4:
                assert length==64
                pending_rx=p
                return
            if ix==0 and length:
                assert length==7
                uc.mem_write(p,b'\x80%\0\0\0\0\x08')
            if ix==1 and length: transfers.append(bytes(uc.mem_read(p,length)))
            if ix==5: frames.append(bytes(uc.mem_read(p,length)))
            set32(td+4,0)
            done|=v
    cpu.hook_add(UC_HOOK_MEM_READ,rd,begin=0xe6000000,end=0xe6000003)
    cpu.hook_add(UC_HOOK_MEM_READ,rd,begin=USB,end=USB+0x300)
    cpu.hook_add(UC_HOOK_MEM_WRITE,wr,begin=0xf0000000,end=0xffffffff)
    cpu.emu_start(entry+12,0,count=6000000)
    assert outputs=={9} and cleared==allowed and set(muxed)==allowed|{0,9,96,97}
    assert b'dlm16k_err=0 axi16k_err=0' in uart,uart
    assert len(leds)>2000,len(leds)
    if fault:
        assert b'xip=FAIL' in uart and b'core=FAIL' in uart and not started,uart
        assert sum(b and not a for (_,a),(ms,b) in zip(leds,leds[1:]) if ms<1900)==3
        print('PASS bad CRC + PHY timeout: UART fault report, four flashes, loop alive')
        return
    assert b'xip=OK' in uart and b'core=OK' in uart,uart
    assert [len(t) for t in transfers]==[8,18,9,67,44,7],transfers
    assert transfers[-1]==b'\x80%\0\0\0\0\x08'
    assert frames and b'K1,K2,K3,BOOT=1,1,1,1 chords=1' in frames[-1],frames[-1:]
    assert b'keys=0 seen=F' in frames[-1] and b'q=1 echo=1234ABCD' in frames[-1]
    assert b'SCL_SDA_A,B,UI=11,11,11' in frames[-1]
    print('PASS image header, startup, RAM, CRC, timer wrap, GPIO output whitelist, LED, UART, USB requests and nonce, four keys, bounce and simultaneous keys')
if __name__=='__main__':
    test()
    test(True)
