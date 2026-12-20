"""Run the RV32 instructions with mocked MMIO. This is not a silicon simulation."""
from pathlib import Path
from struct import unpack_from,pack
from unicorn import Uc, UC_ARCH_RISCV, UC_MODE_RISCV32, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE,UC_PROT_READ,UC_PROT_EXEC
import re
img=Path(__file__).with_name('blink.bin').read_bytes()
assert len(img)==0x4000 and unpack_from('<4I',img,0x400)==(0xfcf90002,5,0x1000,0)
assert unpack_from('<BBHIHBBHH',img,0x1000)==(191,16,144,0,0,0,1,0,0)
off,n,flags,_,addr,_,entry,_=unpack_from('<8I',img,0x1010)
assert flags==0 and 0<n<=4096 and 0x80001000+off==addr==entry==0x80003000
for uart_ready in (True,False):
    cpu=Uc(UC_ARCH_RISCV,UC_MODE_RISCV32)
    cpu.mem_map(0x80000000,len(img),UC_PROT_READ|UC_PROT_EXEC)
    cpu.mem_write(0x80000000,img)
    cpu.mem_map(0x200000,0x20000)
    for p in [0xf00d0000,0xf00d8000,0xf4040000,0xe6000000,0xf0040000,0xf4000000,0xf4001000]:
        cpu.mem_map(p,4096)
    if uart_ready: cpu.mem_write(0xf0040034,pack('<I',32))
    ticks=0xfff00000
    edges=[]; tx=bytearray(); regs={}
    def rd(uc,access,a,s,v,user):
        global ticks
        if a==0xe6000000:
            ticks+=24000
            uc.mem_write(a,pack('<I',ticks&0xffffffff))
    def wr(uc,access,a,s,v,user):
        if 0x200000<=a<0x220000:return
        assert s==4 and a in (0xf4000904,0xf4000804,0xf4000814,0xf4001804,0xf4001850,0xf00d8024,0xf00d0104,0xf00d0204,0xf00d010c,0xf4040048,0xf4040000,0xf004002c,0xf0040014,0xf0040020,0xf0040024,0xf0040030),hex(a)
        if a in (0xf00d0104,0xf00d0204,0xf00d010c):assert v==512
        if a==0xf00d010c:
            edges.append(ticks)
            if len(edges)==10:uc.emu_stop()
        if a==0xf0040020 and regs.get(0xf004002c)==3:tx.append(v)
        regs[a]=v
    cpu.hook_add(UC_HOOK_MEM_READ,rd)
    cpu.hook_add(UC_HOOK_MEM_WRITE,wr)
    cpu.emu_start(entry,0,count=200000)
    assert len(edges)==10 and all(b-a==12000000 for a,b in zip(edges,edges[1:])),edges
    assert regs[0xf4040048]==0 and regs[0xf00d8024]==0 and regs[0xf00d0204]==512
    assert regs[0xf4000814]==16 and regs[0xf4000904]==1 and regs[0xf4040000]==2
    if uart_ready:assert len(re.findall(rb'PocketLab R1  HPM6P81  CPU0 ~[0-9]{3} MHz  PA09 blink 1 Hz\r\n',tx))==2,tx
    else:assert not tx
    print('PASS: UART ready =',uart_ready,'10 PA09 toggles, 12000000 ticks apart, including timer rollover.')
