from pathlib import Path
import subprocess,re,json,math
P=Path(__file__).resolve().parent;P.mkdir(exist_ok=True)
rows=[];net=['* PocketLab modules: lumped SPI interconnect sweep; NOT a vendor/IBIS model.']
for resistance,label in [(38,'baseline_host33'),(120,'host33_module82'),(125,'module_miso120')]:
 for lnh in [50,100,150]:
  for cpf in [20,35,60]:
   i=len(rows);rows.append({'id':i,'case':label,'R_total_ohm':resistance,'L_nH':lnh,'C_pF':cpf})
   net += [f'V{i} a{i} 0 PULSE(0 3.3 5n 2n 2n 200n 400n)',f'R{i} a{i} b{i} {resistance}',f'L{i} b{i} c{i} {lnh}n',f'C{i} c{i} 0 {cpf}p']
net += ['.control','set wr_singlescale','set wr_vecnames','tran 0.05n 120n']
for r in rows:
 i=r['id'];net += [f'meas tran peak_{i} MAX v(c{i})',f'meas tran rise_{i} TRIG v(c{i}) VAL=0.33 RISE=1 TARG v(c{i}) VAL=2.97 RISE=1']
net += ['wrdata spi.dat v(c0) v(c8) v(c9) v(c17) v(c18) v(c26)','quit','.endc','.end']
(P/'spi.cir').write_text('\n'.join(net)+'\n')
with (P/'spi.log').open('w') as f:subprocess.run(['ngspice','-b','spi.cir'],cwd=P,stdout=f,stderr=subprocess.STDOUT,check=True)
log=(P/'spi.log').read_text()
for r in rows:
 for field,prefix in [('peak_V','peak'),('rise_s','rise')]:
  m=re.search(rf'^{prefix}_{r["id"]}\s*=\s*([0-9.eE+-]+)',log,re.M);assert m,(r,field);r[field]=float(m.group(1))
 r['within_3V6']=r['peak_V']<=3.6
net=['* I2C 100kHz host pullups, worst value +1%; lumped capacitance sweep','Vcc pwr 0 3.3','Vctl ctl 0 PULSE(1 0 5u 1n 1n 5u 10u)','.model sw SW(Ron=20 Roff=1e12 Vt=0.5 Vh=0.1)']
for i,cpf in enumerate([100,200,250,400]):net += [f'R{i} pwr s{i} 4747',f'C{i} s{i} 0 {cpf}p',f'S{i} s{i} 0 ctl 0 sw']
net += ['.control','set wr_singlescale','set wr_vecnames','tran 1n 10u']
for i in range(4):net += [f'meas tran rise_{i} TRIG v(s{i}) VAL=0.99 RISE=1 TARG v(s{i}) VAL=2.31 RISE=1']
net += ['wrdata i2c.dat v(s0) v(s1) v(s2) v(s3)','quit','.endc','.end']
(P/'i2c.cir').write_text('\n'.join(net)+'\n')
with (P/'i2c.log').open('w') as f:subprocess.run(['ngspice','-b','i2c.cir'],cwd=P,stdout=f,stderr=subprocess.STDOUT,check=True)
log=(P/'i2c.log').read_text();i2c=[]
for i,cpf in enumerate([100,200,250,400]):
 m=re.search(rf'^rise_{i}\s*=\s*([0-9.eE+-]+)',log,re.M);assert m
 t=float(m.group(1));i2c.append({'C_pF':cpf,'rise_30_70_s':t,'analytic_s':.84729786*4747*cpf*1e-12,'meets_100k_1us':t<=1e-6,'meets_400k_300ns':t<=300e-9})
thermal=[]
for ma in [10,100,200,300,600]:
 loss=(5.25-3.3*.985)*(ma/1000)+5.25*80e-6
 thermal.append({'current_mA':ma,'Vin_V':5.25,'Vout_min_V':3.3*.985,'ambient_C':40,'theta_JA_C_per_W':114,'power_W':loss,'estimated_Tj_C':40+loss*114,'below_125C':40+loss*114<125})
result={'spi_assumptions':'Ideal 3.3V 2ns source; driver resistance 5ohm, host series 33ohm; lumped cable/PCB inductance 50-150nH, total load 20-60pF. No rail-clamp model, transmission-line model or actual-card IBIS. Screening only, not a measured waveform.','spi':rows,'i2c':i2c,'thermal':'Steady arithmetic using AP2112 SO8 thetaJA=114C/W datasheet reference; actual PCB enclosure conditions must be measured. No LDO closed-loop/transient model was available or used.','ldo_thermal':thermal}
uart=[];net=['* GPS UART/PPS lumped interconnect screening; 120R series + assumed 5R driver.']
for lnh in [100,200,300]:
 for cpf in [40,80,120]:
  i=len(uart);uart.append({'id':i,'L_nH':lnh,'C_pF':cpf,'R_ohm':125})
  net += [f'V{i} a{i} 0 PULSE(0 3.3 5n 2n 2n 10u 20u)',f'R{i} a{i} b{i} 125',f'L{i} b{i} c{i} {lnh}n',f'C{i} c{i} 0 {cpf}p']
net += ['.control','set wr_singlescale','set wr_vecnames','tran 0.1n 200n']
for r in uart:
 i=r['id'];net += [f'meas tran peak_{i} MAX v(c{i})',f'meas tran rise_{i} TRIG v(c{i}) VAL=0.33 RISE=1 TARG v(c{i}) VAL=2.97 RISE=1']
net += ['wrdata uart.dat v(c0) v(c6) v(c8)','quit','.endc','.end']
(P/'uart.cir').write_text('\n'.join(net)+'\n')
with (P/'uart.log').open('w') as f:subprocess.run(['ngspice','-b','uart.cir'],cwd=P,stdout=f,stderr=subprocess.STDOUT,check=True)
log=(P/'uart.log').read_text()
for r in uart:
 for field,prefix in [('peak_V','peak'),('rise_s','rise')]:
  m=re.search(rf'^{prefix}_{r["id"]}\s*=\s*([0-9.eE+-]+)',log,re.M);assert m;r[field]=float(m.group(1))
result['uart']=uart
result['uart_assumptions']='Ideal 3.3V, 2ns edge, 5ohm driver plus 120ohm resistor. Total 100-300nH, 40-120pF. Covers a wider lumped load range for two short internal cables. Not an RF or GNSS reception simulation.'
(P/'metrics.json').write_text(json.dumps(result,indent=2))
for label in ['baseline_host33','host33_module82','module_miso120']:
 rr=[r for r in rows if r['case']==label];print(label,'max peak',max(r['peak_V'] for r in rr),'max rise ns',max(r['rise_s'] for r in rr)*1e9,'pass',sum(r['within_3V6'] for r in rr),'/',len(rr))
print('I2C',i2c);print('LDO',thermal)
