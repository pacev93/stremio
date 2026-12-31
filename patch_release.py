#!/usr/bin/env python3
"""Reproducibly patch ONLY the DTS priority decision in the official v1.2.1 IPK.
The original executable's configuration is opaque: no keys are extracted, decoded,
or moved to another file. All original load addresses and bytes are retained
except one ARM branch, program-header file offsets and size of the executable
segment. Added machine code calls the existing functions and preserves ABI.
"""
import argparse, gzip, hashlib, io, pathlib, struct, tarfile, subprocess

UPSTREAM_IPK_SHA='c67fd17c3e72a0a11a8f5c65a706a32520ebd50a0d0a4027ef3e69ffb0e971f4'
UPSTREAM_BIN_SHA='c5d9575a7e20e1c1c6a3f434b1c146a3dda6729144490e82e4d9ab8270e89330'
HOOK=0x264edc
RESUME=0x264ee0
DONE=0x265068
MODE=0xd04f8
CONVERT=0x29bf78
CAVE=0x465130
FILE_INSERT=0x445130
INSERT_SIZE=0x10000
APP='usr/palm/applications/tv.stremioorigin.app/'
PACKAGE='usr/palm/packages/tv.stremioorigin.app/packageinfo.json'
OLD=b'1.2.1'; NEW=b'1.2.3'

def sha(x): return hashlib.sha256(x).hexdigest()
def branch(src,dst,cond=14,link=False):
    n=dst-src-8
    assert n%4==0 and -(1<<25)<=n<(1<<25)
    return (cond<<28)|0x0a000000|(int(link)<<24)|((n//4)&0xffffff)

def patch_elf(raw):
    assert sha(raw)==UPSTREAM_BIN_SHA,'unexpected executable hash'
    assert raw[:6]==b'\x7fELF\x01\x01'
    assert struct.unpack_from('<I',raw,0x1c)==(52,)
    assert struct.unpack_from('<HH',raw,0x2a)==(32,12)
    ph=[list(struct.unpack_from('<8I',raw,52+32*i)) for i in range(12)]
    rx=[i for i,p in enumerate(ph) if p[0]==1 and p[6]==5]; assert len(rx)==1
    p=ph[rx[0]]
    assert p[1]+p[4]==FILE_INSERT and p[2]+p[5]==CAVE and p[4]==p[5]
    assert min(q[2] for q in ph if q[0]==1 and q[2]>CAVE)>=CAVE+INSERT_SIZE
    assert raw[HOOK-0x20000:HOOK-0x20000+4]==bytes.fromhex('3c108de5')
    # Same as the source: preserve the old instruction, then call the original
    # converter for explicit DTS Convert mode before entering the old fallback.
    words=[0xe58d103c, # str r1,[sp,#0x3c] (original instruction)
           0xe3550001, # cmp r5,#1 (DTS kind)
           branch(CAVE+8,RESUME,1), # bne fallback
           branch(CAVE+12,MODE,14,True),
           0xe3500001, # cmp r0,#1 (Convert mode)
           branch(CAVE+20,RESUME,1),
           0xe1a00004, # mov r0,r4 (selected track)
           0xe28f1014, # add r1,pc,#20 (reason string at +56)
           branch(CAVE+32,CONVERT,14,True),
           0xe3500000, # cmp r0,#0
           branch(CAVE+40,RESUME,0),
           0xe28d8b07, # add r8,sp,#0x1c00 (original continuation's scratch pointer)
           0xe2888058, # add r8,r8,#0x58
           branch(CAVE+52,DONE)]
    code=struct.pack('<14I',*words)+b'forced by setting\0'
    code+=b'\0'*(-len(code)%4)
    out=bytearray(raw[:FILE_INSERT]+code+b'\0'*(INSERT_SIZE-len(code))+raw[FILE_INSERT:])
    struct.pack_into('<I',out,HOOK-0x20000,branch(HOOK,CAVE))
    for i,q in enumerate(ph):
        if i==rx[0]: q[4]+=len(code); q[5]+=len(code)
        elif q[1]>=FILE_INSERT: q[1]+=INSERT_SIZE
        # All memory addresses and flags are identical to the official release.
        assert q[0]!=1 or q[1]%q[7]==q[2]%q[7]
        struct.pack_into('<8I',out,52+32*i,*q)
    # Verify original bytes in both halves of the executable and all opaque data.
    restored=bytearray(out[:FILE_INSERT]+out[FILE_INSERT+INSERT_SIZE:]);restored[52:52+12*32]=raw[52:52+12*32];restored[HOOK-0x20000:HOOK-0x20000+4]=raw[HOOK-0x20000:HOOK-0x20000+4]
    assert restored==raw
    return bytes(out)

def replace_version(data):
    assert data.count(OLD)==1
    return data.replace(OLD,NEW)

def tar_update(tarbytes, *, is_control=False):
    # Preserve the original tar headers (including positive mtimes and webOS
    # permissions), changing only the modified file's size and checksum.
    import zlib
    assert tarbytes[:4] == b'\x1f\x8b\x08\x00'  # original has a plain 10-byte gzip header
    raw=gzip.decompress(tarbytes); out=bytearray(); pos=0; changed=[]
    while pos+512<=len(raw):
        h=bytearray(raw[pos:pos+512])
        if not any(h):
            assert not any(raw[pos:]);break
        size=int(h[124:136].strip(b'\x00 '),8)
        padded=(size+511)//512*512
        filename=bytes(h[:100]).rstrip(b'\x00').decode('utf-8','replace').removeprefix('./')
        data=raw[pos+512:pos+512+size]; dat=data
        if is_control and filename=='control':
            assert dat.count(b'Version: '+OLD)==1
            dat=dat.replace(b'Version: '+OLD,b'Version: '+NEW)
            dat=dat.replace(b'Installed-Size: 23927220',b'Installed-Size: 23992756')
        elif not is_control and filename==APP+'stremioorigin':
            dat=patch_elf(dat)
        elif not is_control and filename in [APP+'appinfo.json',PACKAGE]:
            dat=replace_version(dat)
        if dat==data:
            out.extend(raw[pos:pos+512+padded])
        else:
            changed.append(filename)
            if len(dat)!=size:
                h[124:136]=f'{len(dat):011o}'.encode()+b'\x00'
            h[148:156]=b'        '
            h[148:156]=f'{sum(h):06o}'.encode()+b'\x00 '
            out.extend(h);out.extend(dat);out.extend(b'\0'*(-len(dat)%512))
        pos+=512+padded
    expected=['control'] if is_control else [APP+'stremioorigin',APP+'appinfo.json',PACKAGE]
    assert sorted(changed)==sorted(expected),(changed,expected)
    out.extend(b'\0'*1024);out.extend(b'\0'*(-len(out)%10240))
    # Keep the original nonzero gzip timestamp and header. Standard raw DEFLATE
    # and explicitly computed CRC32/ISIZE form the new valid gzip stream.
    compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
    result=tarbytes[:10]+compressor.compress(out)+compressor.flush()+struct.pack('<II',zlib.crc32(out),len(out)&0xffffffff)
    assert gzip.decompress(result)==bytes(out)
    return result

def repack(raw):
    # webOS 5.x pkgverifier can reject GNU ar archives (slash-suffixed member
    # names, deterministic epoch timestamps). Keep the original ares-package
    # ar headers verbatim, updating member lengths only, and the original pad.
    assert raw[:8]==b'!<arch>\n';out=bytearray(raw[:8]);pos=8;names=[]
    while pos<len(raw):
        h=bytearray(raw[pos:pos+60]);assert h[58:60]==b'`\n'
        name=bytes(h[:16]).decode().strip();names.append(name)
        n=int(h[48:58]);data=raw[pos+60:pos+60+n]
        if name in ('control.tar.gz','data.tar.gz'):
            data=tar_update(data,is_control=name=='control.tar.gz')
        elif name!='debian-binary': raise ValueError(name)
        h[48:58]=str(len(data)).encode().ljust(10,b' ')
        out.extend(h);out.extend(data)
        if len(data)%2:out.extend(b'\n')
        pos+=60+n+(n%2)
    assert names==['debian-binary','control.tar.gz','data.tar.gz']
    return bytes(out)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('original',type=pathlib.Path);ap.add_argument('output',type=pathlib.Path);args=ap.parse_args()
    raw=args.original.read_bytes();assert sha(raw)==UPSTREAM_IPK_SHA,'official package checksum mismatch'
    args.output.write_bytes(repack(raw))
    print('IPK SHA-256:',sha(args.output.read_bytes()))
if __name__=='__main__': main()
