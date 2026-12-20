"""Produce a full, zero-offset XPI0 image for PocketLab R1."""
from pathlib import Path
from elftools.elf.elffile import ELFFile
import os, subprocess, sys, struct, hashlib
os.chdir(Path(__file__).resolve().parent)
def zig(*args):
    subprocess.run([sys.executable, '-m','ziglang', *args],check=True)
zig('cc','-target','riscv32-freestanding-none','-mcpu=generic_rv32+m+zicsr','-mabi=ilp32',
    '-O2','-g0','-std=c11','-Wall','-Wextra','-Werror','-ffreestanding','-fno-builtin',
    '-fno-stack-protector','-msmall-data-limit=0','-mno-relax','-c','blink.c','-o','blink.o')
zig('ld.lld','-m','elf32lriscv','--no-relax','-T','xip.ld','-o','blink.elf','blink.o')
with open('blink.elf','rb') as f:
    elf=ELFFile(f)
    section=elf.get_section_by_name('.image')
    entry=elf.header.e_entry
    assert entry==section.header.sh_addr==0x80003000 and elf.header.e_machine=='EM_RISCV'
    code=section.data()
assert 0<len(code)<=4096
# Follow hpm_sdk HPM6P81 flash_xip.ld and boot/hpm_bootheader.c, one XIP image.
image=bytearray(b'\xff'*0x4000)
struct.pack_into('<4I',image,0x400,0xfcf90002,5,0x1000,0)
image[0x1000:0x1090]=bytes(144)
struct.pack_into('<BBHIHBBHH',image,0x1000,0xbf,0x10,144,0,0,0,1,0,0)
struct.pack_into('<8I',image,0x1010,0x2000,len(code),0,0,entry,0,entry,0)
image[0x3000:0x3000+len(code)]=code
Path('blink.bin').write_bytes(image)
print(f'entry={entry:#x} firmware={len(code)} B  image={len(image)} B')
print('SHA256',hashlib.sha256(image).hexdigest())
Path('blink.o').unlink()
