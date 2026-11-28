import sys, struct, glob; sys.path.insert(0,'tools')
import sfdemo, sfcores
from sflockstep import tk_render
CL=sfdemo.CLOCK; VIS=sfdemo.VIS
d=open('build/t2/tk/flips.bin','rb').read()
TK=[(struct.unpack_from('<QB',d,k)[0]/CL, d[k+9:k+9+8192]) for k in range(0,len(d)-8200,8201)]
idx={}
for i,(t,P) in enumerate(TK): idx.setdefault(P,i)
REC=8+1+0x2000+0x2000+0x6000
sc=None; tot=ok=0; nearn=0; last=-1; bad=[]
for fn in sorted(glob.glob('build/t2/af/*.bin')):
    D=open(fn,'rb').read()
    for k in range(0,len(D)-REC+1,REC):
        t,pg=struct.unpack_from('<dB',D,k); page=D[k+9:k+9+0x2000]
        ram=bytearray(0x10000); ram[0:0x2000]=D[k+9+0x2000:k+9+0x4000]; ram[0x6000:0xC000]=D[k+9+0x4000:k+REC]
        ram[0x2000:0x4000]=page; ram[0x4000:0x6000]=page
        if sc is None: sc=sfcores.Screens(ram)
        sc.ram=ram; sc.update()
        base=0x4000 if pg==2 else 0x2000
        E=bytes(sc.expect(base+o,page[o]) for o in range(0x2000))
        tot+=1
        if E in idx:
            ok+=1; i=idx[E]
            if TK[i][0]<last: print('fora de ordem', t)
            last=TK[i][0]; continue
        # o mais perto em tempo (tk ≈ apple + desvio)
        best=min(range(len(TK)),key=lambda i: sum(1 for o in VIS if TK[i][1][o]!=E[o]) if abs(TK[i][0]-t-50.8)<1.5 else 99999)
        n=sum(1 for o in VIS if TK[best][1][o]!=E[o])
        bad.append((t,pg,TK[best][0],n,sc.kind[base]))
print('quadros do Apple: %d, idênticos a um quadro do TK2000: %d'%(tot,ok))
for b in bad: print('Apple %.2f pág %d %s -> TK %.2f: %d bytes'%(b[0],b[1],b[4],b[2],b[3]))
