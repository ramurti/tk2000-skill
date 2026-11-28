import sys, struct; sys.path.insert(0,'tools')
import dispkg, sfboot
from sftaint import Ap
from a2boot import Mem
from py65.devices.mpu6502 import MPU
dsk=open(dispkg.DSK,'rb').read()
t=int(sys.argv[1]); dur=float(sys.argv[2])
ao=Ap(dsk); mo=MPU(memory=Mem(ao),pc=0); mo.cycletime=list(mo.cycletime); mo.cycletime[0xCE]=6
ao.mpu=mo; ao.fire_from=1<<62; ao.disk_cycles=32
p='build/t2/aws/snap-%d.yaml'%t
pg2=bool(int(next(l for l in open(p) if 'Video Mode:' in l).split(':')[1],16)&0x20)
try:
    sfboot.load_applewin(ao,p)
except SystemExit as e:
    print(t,'pulado:',e); sys.exit()
ao.page2=pg2
t0=mo.processorCycles; last=pg2; f=open('build/t2/af/%03d.bin'%t,'wb'); n=0
while mo.processorCycles-t0<int(dur*1020484):
    mo.step()
    if ao.page2!=last:
        last=ao.page2; b=0x4000 if last else 0x2000
        f.write(struct.pack('<dB',t+(mo.processorCycles-t0)/1020484,2 if last else 1)+bytes(ao.ram[0:0x10000]) if False else struct.pack('<dB',t+(mo.processorCycles-t0)/1020484,2 if last else 1)+bytes(ao.ram[b:b+0x2000])+bytes(ao.ram[0:0x2000])+bytes(ao.ram[0x6000:0xC000]))
        n+=1
print(t,n,'trocas')
