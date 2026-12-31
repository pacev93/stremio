#!/usr/bin/env python3
"""Exercise the machine code from the actual patched official ELF at the decision boundary.
Media converter and mode calls are stubbed; no LG media runtime claimed.
"""
from pathlib import Path
import itertools,struct,sys
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import *
import patch_release as p
orig=Path(sys.argv[1]).read_bytes(); patched=p.patch_elf(orig)
# Exercise the real branch and trampoline at the original executable virtual addresses.
def test(kind,mode,convert,ord,unsup):
    m=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    # Map real executable pages surrounding the hook, trampoline, original
    # call targets, and continuation. Stubbed calls do not need data segments.
    for va in sorted({v&~0xfff for v in [p.HOOK,p.CAVE,p.RESUME,p.DONE,p.MODE,p.CONVERT]}):
        m.mem_map(va,0x1000)
        off=va-0x20000
        m.mem_write(va,patched[off:off+0x1000])
    sp=0x40000000+0x8000;m.mem_map(0x40000000,0x10000)
    values={UC_ARM_REG_R1:unsup,UC_ARM_REG_R4:ord,UC_ARM_REG_R5:kind,UC_ARM_REG_R6:0x13572468,UC_ARM_REG_R7:0x24681357,UC_ARM_REG_R8:0xadbdef,UC_ARM_REG_R9:0x111222,UC_ARM_REG_R10:2,UC_ARM_REG_R11:0x333444,UC_ARM_REG_SP:sp}
    for reg,val in values.items():m.reg_write(reg,val)
    calls=[];end=[]
    def hook(uc,addr,size,_):
        if addr in (p.RESUME,p.DONE):end.append(addr);uc.emu_stop();return
        if addr==p.MODE:
            calls.append('mode');uc.reg_write(UC_ARM_REG_R0,mode)
        elif addr==p.CONVERT:
            calls.append('convert');assert uc.reg_read(UC_ARM_REG_R0)==ord
            assert bytes(uc.mem_read(uc.reg_read(UC_ARM_REG_R1),18))==b'forced by setting\0'
            uc.reg_write(UC_ARM_REG_R0,convert)
        else:return
        for r,v in [(UC_ARM_REG_R1,0x52435679),(UC_ARM_REG_R2,0x1234),(UC_ARM_REG_R3,0x4321),(UC_ARM_REG_R12,0xeeee)]:uc.reg_write(r,v)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    m.hook_add(UC_HOOK_CODE,hook)
    m.emu_start(p.HOOK,0,count=50)
    expected=[] if kind!=1 else ['mode']+(['convert'] if mode==1 else [])
    assert calls==expected,(calls,expected)
    success=kind==1 and mode==1 and convert
    assert end==[p.DONE if success else p.RESUME],end
    assert struct.unpack('<I',m.mem_read(sp+0x3c,4))[0]==unsup
    for reg,val in values.items():
        if reg==UC_ARM_REG_R1:continue
        assert m.reg_read(reg)==(sp+0x1c58 if reg==UC_ARM_REG_R8 and success else val),(reg,m.reg_read(reg),val)
    return 1
count=sum(test(*args) for args in itertools.product([0,1,2],[0,1,2],[0,1],[0,1,3],[0,1]))
print(f'PASS {count} ARM control-flow and preserved-register scenarios from the patched release')
