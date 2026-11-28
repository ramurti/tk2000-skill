import sys, struct, glob, collections; sys.path.insert(0,'tools')
import sfdemo, sfcores
from sflockstep import tk_render
CL=sfdemo.CLOCK; VIS=sfdemo.VIS
d=open('build/t2/tk/flips.bin','rb').read()
TK=[(struct.unpack_from('<QB',d,k)[0]/CL, d[k+9:k+9+8192]) for k in range(0,len(d)-8200,8201)]
REC=9+0x2000+0x2000+0x6000
def img(p):
    r=bytearray(0x10000); r[0x2000:0x4000]=p; return tk_render(r,False).load()
sc=None; rows=[]
for fn in sorted(glob.glob('build/t2/af/*.bin')):
    D=open(fn,'rb').read()
    for k in range(0,len(D)-REC+1,REC):
        t,pg=struct.unpack_from('<dB',D,k); page=D[k+9:k+9+0x2000]
        ram=bytearray(0x10000); ram[0:0x2000]=D[k+9+0x2000:k+9+0x4000]; ram[0x6000:0xC000]=D[k+9+0x4000:k+REC]
        ram[0x2000:0x4000]=page; ram[0x4000:0x6000]=page
        if sc is None: sc=sfcores.Screens(ram)
        sc.ram=ram; sc.update(); base=0x4000 if pg==2 else 0x2000
        E=bytes(sc.expect(base+o,page[o]) for o in range(0x2000))
        cand=[x for x in TK if abs(x[0]-t-50.8)<1.5]
        tt,P=min(cand,key=lambda x: sum(1 for o in VIS if x[1][o]!=E[o]))
        A=img(E); B=img(P)
        dif=[(x,y) for y in range(192) for x in range(280) if A[x,y]!=B[x,y]]
        fora=[(x,y) for x,y in dif if all(A[i,j]==A[x,y] for i in range(max(0,x-2),min(280,x+3)) for j in range(max(0,y-2),min(192,y+3)))]
        rows.append((t,tt,len(dif),len(fora),fora[:3]))
        print('Apple %7.2f TK %7.2f desvio %.2f  pixels %5d  fora das bordas %4d %s'%(t,tt,tt-t,len(dif),len(fora),fora[:3]),flush=True)
