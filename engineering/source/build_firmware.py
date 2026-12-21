from pathlib import Path
import textwrap, json, shutil, csv
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'source/catalogue.json').read_text())
F={}
def add(i,wiring,code,files=None,dependencies='MicroPython on ESP32-S3; kit.py included.',kind='MicroPython'):
 F[i]={'wiring':wiring,'code':textwrap.dedent(code).strip()+'\n','files':files or {},'dependencies':dependencies,'kind':kind}
add(27,'TB6612 AIN1 GPIO4, AIN2 GPIO5, PWMA GPIO6; STBY asserted at 3.3 V. Motor supply separate; grounds common.',
'''
from kit import *
m=Motor(4,5,6)
try:
    for speed in [20,40,60,0,-20,-40,0]:
        print("Command",speed);m.drive(speed);wait(1500)
finally:m.stop()
''')
add(28,'Motor L: 4,5,6; R: 7,8,9. Digital IR L/C/R GPIO10/11/12, active-low on line; adjust after calibration.',
'''
from kit import *
r=Robot();s=[inp(g) for g in (10,11,12)]
try:
    while True:
        left,center,right=[active(x) for x in s]
        if center:r.drive(32,32)
        elif left:r.drive(15,32)
        elif right:r.drive(32,15)
        else:r.stop()
        wait(20)
finally:r.stop()
''')
add(29,'Robot motor pins as kit.py; ultrasonic TRIG13, ECHO14 (3.3 V level-shifted).',
'''
from kit import *
r=Robot();u=Ranger()
try:
    while True:
        d=u.cm();print(d)
        if d is None:r.stop()
        elif d<22:
            r.stop();wait(100);r.drive(-22,22);wait(350);r.stop()
        else:r.drive(30,30)
        wait(100)
finally:r.stop()
''')
add(30,'Analog LDR output GPIO1 (3.3 V maximum), PIR GPIO10, LED GPIO12, driver-controlled fan GPIO13.',
'''
from kit import *
light=adc(1);motion=Pin(10,Pin.IN);lamp=out(12);fan=out(13)
DARK_RAW=28000 # measure light/dark ADC values and revise
try:
    while True:
        raw=avg(light);lamp.value(raw<DARK_RAW);fan.value(motion.value())
        print(raw,motion.value());wait(200)
finally:lamp.value(0);fan.value(0)
''')
add(31,'Four TB6612 channels FL 4/5/6, FR 7/8/9, RL 10/11/12, RR 13/14/15; actual mecanum wheel orientation must be checked.',
'''
from kit import *
motors=[Motor(*pins) for pins in [(4,5,6),(7,8,9),(10,11,12),(13,14,15)]]
def vector(x,y,w):
    v=[y+x+w,y-x-w,y-x+w,y+x-w]
    factor=max(1,max(abs(a) for a in v)/100)
    for motor,s in zip(motors,v):motor.drive(s/factor)
try:
    for x,y,w in [(0,25,0),(25,0,0),(0,0,20),(0,-25,0),(0,0,0)]:
        vector(x,y,w);wait(1000)
finally:
    for m in motors:m.stop()
''')
ble_code='''
from kit import *
r=Robot();b=BLECommands("STEM_Robot");last=ms()
try:
    while True:
        cmd=b.get()
        if cmd:
            drive_cmd(r,cmd[:1]);last=ms()
        if not b.connected or elapsed(last)>700:r.stop()
        wait(25)
finally:r.stop()
'''
add(32,'Robot motor pins as kit.py. Connect a BLE GATT client to STEM_Robot; write F/B/L/R/S to RX UUID 6E400002-B5A3-F393-E0A9-E50E24DCCA9E at least every 500 ms. Demo network, controlled area only.',ble_code)
add(33,'No hardware needed for planner.py. Optional robot motors as kit.py. Timed motion is a supervised demo, not localization; calibrate cell travel and turns, keep robot lifted initially.',
'''
# MicroPython: compute shortest path on a small grid. Prints path; no automatic actuation.
from planner import bfs
grid=["....",".##.","....","...."]
path=bfs(grid,(0,0),(3,3))
print("Path:",path)
''',{'planner.py':'''
def bfs(grid,start,goal):
    q=[start];prev={start:None}
    while q:
        r,c=q.pop(0)
        if (r,c)==goal:
            path=[];p=goal
            while p is not None:path.append(p);p=prev[p]
            return path[::-1]
        for dr,dc in [(0,1),(1,0),(-1,0),(0,-1)]:
            p=(r+dr,c+dc)
            if 0<=p[0]<len(grid) and 0<=p[1]<len(grid[0]) and grid[p[0]][p[1]]!='#' and p not in prev:
                prev[p]=(r,c);q.append(p)
    return []
'''})
add(34,'ESP32 with I2C SHT31 GPIO1 SDA, GPIO2 SCL. Motor drive pins per kit.py; motor remains stopped by this telemetry example. Edit config.py and install umqtt.simple.',
'''
from kit import *
from config import *
r=Robot();r.stop();bus=i2c()
wifi(WIFI_SSID,WIFI_PASSWORD);c=mqtt(b'robot34',MQTT_HOST,MQTT_PORT)
try:
    while True:
        t,h=sht31(bus)
        c.publish(b'stem/robot34/status',json.dumps({"temp_C":round(t,2),"humidity_pct":round(h,2),"motion":"stopped"}).encode())
        wait(2000)
finally:r.stop();c.disconnect()
''',dependencies='MicroPython + umqtt.simple; local broker; kit.py and config.py included.')
add(35,'Ultrasonic TRIG13, ECHO14 via level adapter. LED GPIO12. For ToF use matching driver instead.',
'''
from kit import *
u=Ranger();led=out(12)
while True:
    d=u.cm();led.value(d is not None and d<20);print("Distance cm:",d);wait(250)
''')
add(36,'Motor A 4/5/6. Encoder pulse output GPIO10 (3.3 V logic). Set PPR to measured pulses per motor/output shaft revolution.',
'''
from kit import *
m=Motor(4,5,6);encoder=Pin(10,Pin.IN,Pin.PULL_UP);count=0
PPR=20;TARGET_RPM=60;speed=20
def pulse(p):
    global count
    count+=1
encoder.irq(trigger=Pin.IRQ_RISING,handler=pulse)
try:
    while True:
        start=ms();wait(1000);n=machine.disable_irq();p=count;count=0;machine.enable_irq(n)
        rpm=p*60000/(PPR*max(1,elapsed(start)))
        speed=clamp(speed+0.08*(TARGET_RPM-rpm),0,60)
        m.drive(speed);print("rpm",rpm,"duty%",speed)
finally:m.stop();encoder.irq(handler=None)
''')
add(37,'Servo signals GPIO4,5,6,7; independent rated 5 V servo supply and common ground. Verify pulse range and each joint limit; start without loaded gripper.',
'''
from kit import *
joint=[Servo(g,30,150) for g in (4,5,6,7)]
def pose(angles):
    for s,a in zip(joint,angles):s.set(a);wait(250)
try:
    for ang in [(90,90,90,100),(55,75,110,100),(55,75,110,65),(90,90,90,65),(120,90,90,100)]:
        pose(ang);wait(700)
finally:pose((90,90,90,100))
''')
add(38,'SHT31 and optional SSD1306 use I2C SDA1/SCL2; local broker host in config.py.',
'''
from kit import *
from config import *
bus=i2c();display=oled(bus);wifi(WIFI_SSID,WIFI_PASSWORD);c=mqtt(b'stem38',MQTT_HOST,MQTT_PORT)
try:
    while True:
        t,h=sht31(bus);data={"temp_C":round(t,2),"humidity_pct":round(h,2),"uptime_ms":ms()}
        show(display,"Telemetry",str(data["temp_C"])+" C",str(data["humidity_pct"])+" %")
        c.publish(b'stem/telemetry',json.dumps(data).encode());wait(2000)
finally:c.disconnect()
''',dependencies='MicroPython; umqtt.simple; optional ssd1306.py driver; local MQTT broker.')
add(39,'Conveyor motor 4/5/6; active-low IR GPIO10; servo signals 11/12/13/14. Separate motor/servo power. Use lightweight samples; guard rollers.',
'''
from kit import *
m=Motor(4,5,6);detect=inp(10);j=[Servo(g,30,150) for g in (11,12,13,14)]
def pose(a):
    for s,v in zip(j,a):s.set(v);wait(150)
try:
    while True:
        if active(detect):
            m.stop();pose((90,75,105,65));wait(500);pose((125,90,90,100));wait(500)
            # Require sensor clear before restarting.
            start=ms()
            while active(detect) and elapsed(start)<2500:wait(50)
            if active(detect):break
        else:m.drive(24)
        wait(50)
finally:m.stop()
''')
add(40,'Two sets of LEDs (red/yellow/green) A GPIO4/5/6, B GPIO7/8/9 via resistors. Classroom model only.',
'''
from kit import *
a=[out(g) for g in (4,5,6)];b=[out(g) for g in (7,8,9)]
def state(a_idx,b_idx,t):
    for i,p in enumerate(a):p.value(i==a_idx)
    for i,p in enumerate(b):p.value(i==b_idx)
    wait(t)
while True:
    state(2,0,4000);state(1,0,1200);state(0,0,500)
    state(0,2,4000);state(0,1,1200);state(0,0,500)
''')
add(41,'Seven pip LEDs GPIO4–10 with resistors; button GPIO11 to GND. Pips indexes 0 TL,1 TR,2 ML,3 MR,4 BL,5 BR,6 center.',
'''
from kit import *
import random
led=[out(x) for x in range(4,11)];button=inp(11)
patterns={1:[6],2:[0,5],3:[0,5,6],4:[0,1,4,5],5:[0,1,4,5,6],6:[0,1,2,3,4,5]}
while True:
    if active(button):
        wait(30)
        if active(button):
            n=random.randint(1,6)
            for i,p in enumerate(led):p.value(i in patterns[n])
            print(n)
            while active(button):wait(20)
    wait(10)
''')
add(42,'3×6 button matrix rows 4/5/6, columns 7–12 with pull-ups; one switch at a time. LEDs EVEN13, ODD14, PRIME15 via resistors.',
'''
from kit import *
rows=[Pin(g,Pin.OPEN_DRAIN,value=1) for g in (4,5,6)]
cols=[inp(g) for g in range(7,13)]
even,odd,prime=[out(g) for g in (13,14,15)]
def scan():
    keys=[]
    for i,r in enumerate(rows):
        r.value(0);time.sleep_us(100)
        for j,c in enumerate(cols):
            if active(c):keys.append(i*6+j+1)
        r.value(1)
    return keys[0] if len(keys)==1 else 0
def isprime(n):
    if n<2:return False
    d=2
    while d*d<=n:
        if n%d==0:return False
        d+=1
    return True
while True:
    n=scan();even.value(n>0 and n%2==0);odd.value(n%2==1);prime.value(isprime(n));wait(25)
''')
add(43,'DS18B20 DQ GPIO4 with 4.7 kΩ pull-up to 3.3 V; optional SSD1306 SDA1/SCL2.',
'''
from kit import *
sensor=DS18(4);display=oled(i2c())
while True:
    t=sensor.read();show(display,"Temperature","%.2f C"%t);wait(1000)
''',dependencies='MicroPython with onewire and ds18x20; optional ssd1306.py.')
add(44,'Active-low IR sensor GPIO10, logic-level MOSFET/pump driver GPIO12; rated flyback path; water demo only, separate supply.',
'''
from kit import *
sense=inp(10);pump=out(12);ready=True
try:
    while True:
        if active(sense) and ready:
            pump.value(1);wait(450);pump.value(0);ready=False
        if not active(sense):ready=True
        wait(50)
finally:pump.value(0)
''')
add(45,'Ultrasonic TRIG13/ECHO14 level-shifted; lid servo GPIO4, verify open/close geometry and guard pinch points.',
'''
from kit import *
u=Ranger();s=Servo(4,45,125);s.set(50);last=ms();opened=False
while True:
    d=u.cm()
    if d is not None and d<15:s.set(120);last=ms();opened=True
    elif opened and elapsed(last)>2500:s.set(50);opened=False
    wait(150)
''')
add(46,'Approach IR GPIO10, exit IR GPIO11 active-low; gate servo GPIO4, warning LED GPIO12. Tabletop toy only; not safety control.',
'''
from kit import *
a=inp(10);b=inp(11);s=Servo(4,45,135);lamp=out(12);s.set(125);closed=False
while True:
    if active(a) and not closed:
        lamp.value(1);wait(500);s.set(50);closed=True
    if closed and active(b):
        wait(400);s.set(125);lamp.value(0);closed=False
    wait(30)
''')
add(47,'Parking sensors GPIO10–13 active-low, entry GPIO14; barrier servo GPIO4; optional OLED I2C GPIO1/2.',
'''
from kit import *
spaces=[inp(g) for g in range(10,14)];entry=inp(14);s=Servo(4,45,125);d=oled(i2c());s.set(50)
while True:
    free=sum(not active(p) for p in spaces);show(d,"Free: "+str(free))
    if free>0 and active(entry):s.set(120);wait(1500);s.set(50)
    wait(250)
''')
add(48,'HX711 DT GPIO4, SCK GPIO5; load cell to HX711 E+/E-/A+/A- by its datasheet. Optional OLED 1/2. Calibrate factor using known weight.',
'''
from kit import *
hx=HX711(4,5);d=oled(i2c())
print("Place empty platform, then tare");wait(2000);tare=hx.avg()
COUNTS_PER_GRAM=None # set after reference weight calibration
while True:
    raw=hx.avg()-tare
    if COUNTS_PER_GRAM:show(d,"Mass", "%.1f g"%(raw/COUNTS_PER_GRAM))
    else:show(d,"Uncalibrated","Counts: "+str(round(raw)))
    wait(500)
''')
add(49,'Capacitive soil sensor analog GPIO1, pump driver GPIO12. Calibrate dry/wet readings and check max ADC voltage.',
'''
from kit import *
soil=adc(1);pump=out(12)
DRY=47000;WET=23000 # example calibration; measure before use
try:
    while True:
        raw=avg(soil);print("Soil raw",raw)
        if raw>DRY:
            pump.value(1);wait(800);pump.value(0);wait(15000)
        elif raw<WET:pump.value(0)
        wait(2000)
finally:pump.value(0)
''')
add(50,'Four LDR divider outputs TL/TR/BL/BR GPIO1/2/3/4 (3.3 V max); pan/tilt servo signal GPIO10/11. Verify mechanical limits.',
'''
from kit import *
a=[adc(p) for p in (1,2,3,4)];pan=Servo(10,45,135);tilt=Servo(11,50,130)
while True:
    tl,tr,bl,br=[avg(x) for x in a]
    dx=(tl+bl)-(tr+br);dy=(tl+tr)-(bl+br)
    if abs(dx)>2000:pan.set(pan.angle+(1 if dx>0 else -1))
    if abs(dy)>2000:tilt.set(tilt.angle+(1 if dy>0 else -1))
    wait(120)
''')
add(51,'Motor A GPIO4/5/6; bottom/top normally-closed limit circuits GPIO10/11; up/down buttons GPIO12/13 to GND. Confirm switch meaning; model lift only.',
'''
from kit import *
m=Motor(4,5,6)
bottom,top,up,down=[inp(g) for g in (10,11,12,13)]
# NC limit: closed to GND when clear, opens / reads high at travel end or broken wire.
try:
    while True:
        if active(up) and not active(down) and top.value()==0:
            start=ms()
            while active(up) and top.value()==0 and elapsed(start)<3000:m.drive(25);wait(20)
        elif active(down) and not active(up) and bottom.value()==0:
            start=ms()
            while active(down) and bottom.value()==0 and elapsed(start)<3000:m.drive(-25);wait(20)
        m.stop();wait(40)
finally:m.stop()
''')
add(52,'SHT31 SDA GPIO1, SCL GPIO2; optional OLED on same bus. BME280 alternative requires a matching driver.',
'''
from kit import *
b=i2c();d=oled(b)
print("uptime_ms,temp_C,humidity_pct")
while True:
    try:
        t,h=sht31(b);print("%d,%.2f,%.2f"%(ms(),t,h))
        if d:show(d,"Weather","%.2f C"%t,"%.1f %%"%h)
    except (OSError,ValueError) as e:print("Sensor error",e)
    wait(2000)
''')
add(53,'SHT31 I2C GPIO1/2; soil sensor ADC GPIO3; fan driver GPIO12; pump driver GPIO13; low-voltage supplies.',
'''
from kit import *
b=i2c();soil=adc(3);fan=out(12);pump=out(13);last=ms()-20000
try:
    while True:
        t,h=sht31(b);raw=avg(soil)
        if t>30:fan.value(1)
        elif t<28:fan.value(0)
        if raw>47000 and elapsed(last)>15000:
            pump.value(1);wait(600);pump.value(0);last=ms()
        print(t,h,raw);wait(1000)
finally:fan.value(0);pump.value(0)
''')
add(54,'Low level dry switch GPIO10, high level full switch GPIO11 (contact to ground on condition), pump driver GPIO12.',
'''
from kit import *
low=inp(10);high=inp(11);pump=out(12);started=ms();running=False;fault=False
try:
    while True:
        if active(high) or (running and elapsed(started)>5000):
            pump.value(0);fault=running and not active(high);running=False
        if not active(low) and not active(high):fault=False
        if active(low) and not active(high) and not running and not fault:
            pump.value(1);started=ms();running=True
        wait(50)
finally:pump.value(0)
''')
add(55,'UART RFID ASCII-output reader, 9600 baud TX from reader to ESP RX GPIO18, voltage matched; ESP TX17 optional; OLED SDA1/SCL2. Use sample IDs only.',
'''
from kit import *
from machine import UART
reader=UART(1,baudrate=9600,tx=17,rx=18,timeout=100);d=oled(i2c());seen=set()
while True:
    line=reader.readline()
    if line:
        tag=line.strip().decode('ascii','ignore')[:24]
        if tag and tag not in seen:
            seen.add(tag);show(d,"Sample tag",tag);print("Demo count:",len(seen))
    wait(100)
''')
add(56,'ASCII UART RFID reader RX18/TX17 at 9600, servo GPIO4 with separate supply. Set permitted demo card ID in code. Not a security lock.',
'''
from kit import *
from machine import UART
u=UART(1,baudrate=9600,tx=17,rx=18,timeout=100);s=Servo(4,45,125);s.set(50)
ALLOWED={"DEMO001"} # replace with observed classroom card ID
while True:
    raw=u.readline()
    if raw:
        tag=raw.strip().decode('ascii','ignore')
        if tag in ALLOWED:s.set(120);print("Demo access");wait(1500);s.set(50)
        else:print("Not a demo card")
    wait(50)
''')
add(57,'Two motors per kit.py. BLE client sends F/B/L/R/S to RX characteristic at 500 ms or faster; timeout stops.',ble_code)
udp_rx='''
from kit import *
from config import *
import socket
r=Robot();wifi(WIFI_SSID,WIFI_PASSWORD)
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);s.bind(('0.0.0.0',UDP_PORT));s.settimeout(.15);last=ms()
try:
    while True:
        try:
            data,addr=s.recvfrom(16)
            cmd=data.strip().upper()[:1]
            if cmd in (b'F',b'B',b'L',b'R',b'S'):drive_cmd(r,cmd);last=ms()
        except OSError:pass
        if elapsed(last)>600:r.stop()
        wait(20)
finally:r.stop();s.close()
'''
add(58,'Two ESP32 nodes. Robot uses kit.py motor wiring; handheld ADXL345 SDA1/SCL2, set ROBOT_IP. Use isolated lab Wi-Fi; receiver stops on timeout.',
udp_rx,{'gesture_transmitter.py':'''
from kit import *
from config import *
import socket
wifi(WIFI_SSID,WIFI_PASSWORD);imu=ADXL345(i2c());s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
while True:
    x,y,z=imu.xyz()
    cmd=b'S'
    if abs(x)>.25 and abs(x)>abs(y):cmd=b'R' if x>0 else b'L'
    elif abs(y)>.25:cmd=b'F' if y>0 else b'B'
    s.sendto(cmd,(ROBOT_IP,UDP_PORT));wait(100)
'''},dependencies='Two ESP32-S3 MicroPython boards; lab Wi-Fi; kit.py and config.py included.')
add(59,'GNSS UART output TX to RX GPIO18, MCU TX17 optional; baud 9600 or module setting. Use a stationary demonstration or consented sample.',
'''
from kit import *
from machine import UART
u=UART(1,baudrate=9600,tx=17,rx=18,timeout=200)
def coordinate(value,direction):
    x=float(value);degrees=int(x//100);v=degrees+(x-degrees*100)/60
    return -v if direction in ("S","W") else v
while True:
    raw=u.readline()
    if raw:
        try:
            a=raw.decode().strip().split(',')
            if a[0].endswith('RMC') and a[2]=='A':
                print(json.dumps({"lat":coordinate(a[3],a[4]),"lon":coordinate(a[5],a[6]),"utc":a[1]}))
            elif a[0].endswith('RMC'):print("No valid fix")
        except (ValueError,IndexError,UnicodeError):pass
    wait(20)
''')
add(60,'ESP32 BLE observer; configure BEACONS with known classroom beacon MACs (colon-free uppercase hex). No scanning for personal tracking.',
'''
from kit import *
import bluetooth,binascii
ble=bluetooth.BLE();ble.active(True);rssi={}
BEACONS={"AABBCCDDEE01":"Zone A","AABBCCDDEE02":"Zone B"} # sample; replace
def irq(ev,data):
    if ev==5:
        addr_type,addr,adv_type,dbm,payload=data
        mac=binascii.hexlify(bytes(addr)).decode().upper()
        if mac in BEACONS:rssi[mac]=dbm if mac not in rssi else .65*rssi[mac]+.35*dbm
ble.irq(irq)
while True:
    rssi.clear();ble.gap_scan(3000,30000,30000,False);wait(3200)
    if rssi:
        best=max(rssi,key=rssi.get);print(BEACONS[best],round(rssi[best],1),"dBm")
    else:print("No known beacons")
    wait(700)
''')
add(61,'Analog pH and EC interface outputs to ADC GPIO1/2, verify signal conditioning and 3.3 V max; DS18B20 GPIO4 with pull-up. Calibrate with two known standards. School demo only, not potable-water certification.',
'''
from kit import *
ph=adc(1);ec=adc(2);temp=DS18(4)
PH_POINTS=None # [(ADC count,pH), (ADC count,pH)] measured at two standards
EC_POINTS=None # [(ADC count,mS/cm), (ADC count,mS/cm)] measured at two standards
def scale(x,points):
    if not points:return None
    (x1,y1),(x2,y2)=points
    if x1==x2:raise ValueError("Invalid calibration")
    return y1+(x-x1)*(y2-y1)/(x2-x1)
while True:
    p=avg(ph);e=avg(ec);t=temp.read()
    print(json.dumps({"ph_raw":p,"ec_raw":e,"pH":scale(p,PH_POINTS),"EC_mS_cm":scale(e,EC_POINTS),"temperature_C":t,"calibrated":bool(PH_POINTS and EC_POINTS)}))
    wait(1200)
''')
add(62,'ONLY isolated low-voltage bench demo. Voltage divider and low-voltage current sensor analog output to ADC GPIO1/2; verify calibrated 3.3 V ranges. No mains.',
'''
from kit import *
voltage=adc(1);current=adc(2)
# Each calibration: two (ADC counts, measured units) points.
V_CAL=None;A_CAL=None;wh=0;last=ms()
def scale(x,p):
    if not p:return None
    (x1,y1),(x2,y2)=p
    return y1+(x-x1)*(y2-y1)/(x2-x1)
while True:
    vraw,araw=avg(voltage),avg(current);v=scale(vraw,V_CAL);a=scale(araw,A_CAL)
    dt=elapsed(last)/3600000;last=ms()
    if v is not None and a is not None:
        w=v*a;wh+=w*dt;print(v,a,w,wh)
    else:print("Uncalibrated ADC",vraw,araw)
    wait(500)
''')
add(63,'TCS34725 I2C GPIO1/2; sorting gate servo GPIO4; active-low sample sensor GPIO10. Calibrate under controlled illumination.',
'''
from kit import *
c=TCS34725(i2c());s=Servo(4,45,135);d=inp(10);s.set(90)
while True:
    if active(d):
        r,g,b,clear=c.rgb();ch=max((r,"red"),(g,"green"),(b,"blue"))[1]
        if clear<50:ch="unknown"
        s.set({"red":50,"green":90,"blue":130,"unknown":90}[ch]);print(ch,r,g,b);wait(700)
        while active(d):wait(40)
        s.set(90)
    wait(40)
''')
add(64,'Conveyor motor 4/5/6, entrance IR GPIO10 and blockage IR GPIO11 (active low). Guard belt and rollers.',
'''
from kit import *
motor=Motor(4,5,6);entry=inp(10);block=inp(11);last=False;count=0;t=None
try:
    while True:
        now=active(entry)
        if now and not last:count+=1;print("Items:",count)
        last=now
        if active(block):
            if t is None:t=ms()
            if elapsed(t)>1500:motor.stop();print("Blocked; reset after clearing");break
        else:t=None
        motor.drive(25);wait(25)
finally:motor.stop()
''')
add(65,'Laptop or Raspberry Pi with camera. Keep images local, obtain participant permission. No hardware firmware required.',
'''
import cv2
face=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
cap=cv2.VideoCapture(0)
try:
    if not cap.isOpened():raise RuntimeError("Camera unavailable")
    while True:
        ok,frame=cap.read()
        if not ok:break
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        for x,y,w,h in face.detectMultiScale(gray,1.2,5,minSize=(40,40)):
            cv2.rectangle(frame,(x,y),(x+w,y+h),(0,200,0),2)
        cv2.imshow("Local face detection (not recognition)",frame)
        if cv2.waitKey(1)&255==ord("q"):break
finally:cap.release();cv2.destroyAllWindows()
''',dependencies='Desktop Python: pip install opencv-python. Camera available; no recording.',kind='Desktop Python')
add(66,'ESP32 robot receiver uses motor kit pins and config.py. Desktop computer with microphone runs voice_sender.py; download authorized Vosk model separately; isolated lab Wi-Fi.',
udp_rx,{'voice_sender.py':'''
# Run on desktop Python. pip install vosk sounddevice
import argparse, json, queue, socket
import sounddevice as sd
from vosk import Model,KaldiRecognizer
p=argparse.ArgumentParser();p.add_argument("--model",required=True);p.add_argument("--robot-ip",required=True);p.add_argument("--port",type=int,default=5005);a=p.parse_args()
q=queue.Queue();s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
rec=KaldiRecognizer(Model(a.model),16000,'["forward","back","left","right","stop","[unk]"]')
mapping={"forward":b"F","back":b"B","left":b"L","right":b"R","stop":b"S"}
def cb(indata,frames,t,status):
    q.put(bytes(indata))
with sd.RawInputStream(samplerate=16000,blocksize=4000,dtype="int16",channels=1,callback=cb):
    try:
        while True:
            if rec.AcceptWaveform(q.get()):
                word=json.loads(rec.Result()).get("text","")
                cmd=mapping.get(word,b"S");s.sendto(cmd,(a.robot_ip,a.port));print(word,cmd)
    except KeyboardInterrupt:s.sendto(b"S",(a.robot_ip,a.port))
'''},dependencies='MicroPython robot; desktop Python packages vosk, sounddevice and separately downloaded Vosk language model. Voice moves only briefly due to watchdog.')
classifier_train='''
# Train a compact educational classifier on folders dataset/<class_name>/*.jpg
import argparse, pathlib, cv2, numpy as np, joblib
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
def features(im):
    im=cv2.resize(im,(64,64));hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV)
    h=cv2.calcHist([hsv],[0,1],None,[16,8],[0,180,0,256]).flatten()
    return h/(h.sum()+1e-7)
def main():
    p=argparse.ArgumentParser();p.add_argument("dataset");p.add_argument("--output",default="classifier.joblib");a=p.parse_args()
    X=[];y=[]
    for label in sorted(pathlib.Path(a.dataset).iterdir()):
        if not label.is_dir():continue
        for f in label.iterdir():
            im=cv2.imread(str(f))
            if im is not None:X.append(features(im));y.append(label.name)
    if len(set(y))<2 or min(y.count(k) for k in set(y))<5:raise SystemExit("Need >= 2 classes and >= 5 images per class; collect substantially more for useful validation.")
    test_count=max(len(set(y)),int(len(y)*.25))
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=test_count,random_state=42,stratify=y)
    model=LogisticRegression(max_iter=1500).fit(Xtr,ytr)
    print(classification_report(yte,model.predict(Xte),zero_division=0))
    joblib.dump(model,a.output)
if __name__=="__main__":main()
'''
classifier_camera='''
import argparse,joblib,cv2
from train_classifier import features
p=argparse.ArgumentParser();p.add_argument("--model",default="classifier.joblib");a=p.parse_args()
model=joblib.load(a.model);cap=cv2.VideoCapture(0)
try:
    if not cap.isOpened():raise RuntimeError("Camera unavailable")
    while True:
        ok,im=cap.read()
        if not ok:break
        pred=model.predict_proba([features(im)])[0];k=int(pred.argmax());name=model.classes_[k]
        label=f"{name} {pred[k]:.2f}" if pred[k]>=.65 else "Uncertain"
        cv2.putText(im,label,(15,35),cv2.FONT_HERSHEY_SIMPLEX,.8,(0,255,0),2)
        cv2.imshow("Classroom classifier",im)
        if cv2.waitKey(1)&255==ord('q'):break
finally:cap.release();cv2.destroyAllWindows()
'''
add(67,'Desktop camera, clean sample materials, labelled images in dataset/paper, dataset/plastic etc. Optional gate servo signal GPIO4; ESP32 receives single P/L/S serial bytes from trusted desktop. Start with classification only.',
'''
# ESP32 optional sorting gate: USB REPL input is not used; use UART1 TTL serial adapter.
from kit import *
from machine import UART
u=UART(1,baudrate=115200,tx=17,rx=18,timeout=100);s=Servo(4,45,135)
while True:
    cmd=u.read(1)
    if cmd in (b'P',b'L'):
        s.set(50 if cmd==b'P' else 130);wait(600);s.set(90)
    wait(30)
''',{'train_classifier.py':classifier_train,'camera_demo.py':classifier_camera,'sort_gate_console.py':'''
# Optional gate command console, pip install pyserial; attach a 3.3 V TTL serial adapter.
import argparse,serial
p=argparse.ArgumentParser();p.add_argument("--port",required=True);a=p.parse_args()
with serial.Serial(a.port,115200,timeout=1) as s:
    while True:
        cmd=input("Send P for paper, L for plastic, S to idle, Q to quit: ").strip().upper()
        if cmd=="Q":break
        if cmd in ("P","L","S"):s.write(cmd.encode())
'''},dependencies='Desktop pip install opencv-python numpy scikit-learn joblib; optional pyserial for manually confirmed sort_gate_console.py. Collect own labeled data. Optional ESP32 gate firmware needs 3.3 V TTL USB-UART. Camera demo is classification only.')
add(68,'Desktop camera and leaf samples under consistent light. Dataset folders healthy/affected or other teacher-defined labels. No diagnostic claims; do not rely on model for crop treatment.',
classifier_camera,{'train_classifier.py':classifier_train},dependencies='Desktop pip install opencv-python numpy scikit-learn joblib; collect own labeled data and train classifier first.',kind='Desktop Python')
add(69,'Two drive channels per kit.py (concept assembly shows 4 wheels; pair motors by side only with appropriately rated drivers), ultrasonic TRIG13/ECHO14 level adapted. Lightweight model, short timed path.',
'''
from kit import *
r=Robot();u=Ranger()
def move(l,rr,duration):
    start=ms()
    while elapsed(start)<duration:
        distance=u.cm()
        if distance is None or distance<20:r.stop();return False
        r.drive(l,rr);wait(70)
    r.stop();return True
try:
    # Short supervised path; calibrate times. Stop if any obstacle.
    for l,rr,t in [(28,28,700),(-22,22,400),(28,28,700)]:
        if not move(l,rr,t):print("Path blocked");break
finally:r.stop()
''')
add(70,'Multiple classroom ESP32 nodes. SHT31 SDA1/SCL2; active-low parking input GPIO10; optional traffic LEDs GPIO4/5/6; local lab MQTT broker.',
'''
from kit import *
from config import *
bus=i2c();parking=inp(10);led=[out(p) for p in (4,5,6)]
NODE="city_node_01" # unique per ESP32
wifi(WIFI_SSID,WIFI_PASSWORD);c=mqtt(NODE.encode(),MQTT_HOST,MQTT_PORT);state=0
try:
    while True:
        t,h=sht31(bus)
        for i,p in enumerate(led):p.value(i==state)
        data={"node":NODE,"temp_C":round(t,2),"humidity_pct":round(h,2),"parking_occupied":active(parking),"traffic_state":state}
        c.publish(("stem/city/"+NODE).encode(),json.dumps(data).encode())
        state=(state+1)%3;wait(3000)
finally:
    for p in led:p.value(0)
    c.disconnect()
''',{'dashboard_subscriber.py':'''
# pip install paho-mqtt; subscribe to local classroom broker.
import argparse,json
import paho.mqtt.client as mqtt
p=argparse.ArgumentParser();p.add_argument("--host",default="localhost");p.add_argument("--port",type=int,default=1883);a=p.parse_args()
c=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
def connected(c,u,flags,rc,props):
    if rc==0:c.subscribe("stem/city/#")
def received(c,u,m):
    try:print(m.topic,json.dumps(json.loads(m.payload),indent=2))
    except ValueError:print("Invalid JSON")
c.on_connect=connected;c.on_message=received;c.connect(a.host,a.port);c.loop_forever()
'''},dependencies='MicroPython + umqtt.simple; desktop paho-mqtt for dashboard subscriber; local broker.')
# Optional software for selected analog/mechanical activities; explicitly distinguish from required firmware.
F[18]={'wiring':'Mechanical pendulum and pen; no firmware. Optional CSV plotter for teacher-recorded measurements.','code':textwrap.dedent('''
import argparse,csv
import matplotlib.pyplot as plt
p=argparse.ArgumentParser();p.add_argument("csv",help="CSV header time_s,displacement_mm");a=p.parse_args()
with open(a.csv,newline="") as f:rows=list(csv.DictReader(f))
plt.plot([float(r["time_s"]) for r in rows],[float(r["displacement_mm"]) for r in rows])
plt.xlabel("Time (s)");plt.ylabel("Displacement (mm)");plt.grid();plt.show()
''').strip()+'\n','files':{'sample.csv':'time_s,displacement_mm\n0,0\n0.5,2\n1,-1\n1.5,1\n2,0\n'},'dependencies':'Optional desktop Python + matplotlib.','kind':'Optional Desktop Python'}
# Wiring notes for mechanical / hardwired projects (no firmware).
N={
1:'Mechanical: axle guides and 4 wheels; fit balloon and nozzle holder under supervision; compare distance.',
2:'Mechanical: capture magnets in holders; orient attraction/repulsion; test model without loose magnets accessible to pupils.',
3:'Mechanical: cord passes over wheel and secured hook; use light weights under supervision.',
4:'Mechanical: use secured ring magnets and guide, never loose magnets with young children.',
5:'Mechanical: mount beam on fulcrum; equal-length cords and trays; compare different masses.',
6:'Mechanical: seven shapes and tray; use visual task cards and oversized pieces for younger pupils.',
7:'Mechanical: fit two protected acrylic mirrors at 45 degrees to line of sight; verify image.',
8:'Mechanical low-energy lever demonstration only; teacher supervises a soft foam ball. No high-force launching.',
9:'Mechanical: numbered or dot tiles; match counts and sequences.',
10:'Mechanical: assemble pivoted walker and incline, check friction and motion.',
11:'Mechanical: secure weights in wing pockets, test balance over stand.',
12:'Mechanical: fit lid and shapes; supervise large pieces; verify insertion paths.',
13:'Mechanical: paper aircraft and low-energy supervised guide model; keep clear of faces.',
14:'Mechanical: tension rubber bands lightly; observe vibration/pitch, supervise bands.',
15:'Battery pack (low voltage) → switch → resistor → LED → return. Use resistor sized for supply and LED current.',
16:'Battery → switch → low-voltage DC motor → return; secure eccentric mass and guard moving motor.',
17:'Battery → momentary key → active buzzer or LED+series resistor → return (match ratings).',
19:'Low-voltage light divider/PIR module → appropriately rated transistor or logic MOSFET driver → LED with resistor. Separate threshold calibration.',
20:'IR sensor module → rated transistor/MOSFET driver with flyback protection → low-voltage pump. Use common reference, separate water/electronics.',
21:'LDR divider → comparator/module or transistor switching stage → LED/resistor. Determine polarity and threshold.',
22:'Battery → switch → motor rated for supply → return; protect and guard moving mechanical linkage.',
23:'Mechanical: same balloon car principles, compare mass/friction; no code.',
24:'Mechanical: secure magnets and compare spacing; guide model only.',
25:'Mechanical: needle-free syringes and tubing; demonstrate low-pressure displacement, never compressed gas.',
26:'Mechanical: paper airplane guide and teacher-supervised release; no firmware.'
}
def build():
 for row in DATA:
    i=row['id'];dest=ROOT/'projects'/row['dir'];dest.mkdir(exist_ok=True,parents=True)
    f=F.get(i);codefiles=[]
    if f:
        cd=dest/'code';cd.mkdir(exist_ok=True)
        entry='main.py' if f['kind']=='MicroPython' else ('camera_demo.py' if i==68 else 'demo.py')
        (cd/entry).write_text(f['code'])
        codefiles.append('code/'+entry)
        for name,body in f['files'].items():
            (cd/name).write_text(textwrap.dedent(body).strip()+'\n');codefiles.append('code/'+name)
        if f['kind']=='MicroPython':
            for name in ('kit.py','config.py'):shutil.copy(ROOT/'shared'/name,cd/name)
        wiring=f['wiring'];depends=f['dependencies'];kind=f['kind']
    else:
        wiring=N[i];depends='No required software; teacher-guided experiment.';kind='No code required'
    cad=json.loads((dest/'cad_manifest.json').read_text())
    printed=[x['stl'] for x in cad if x['stl']]
    readme=f"""# {i:02d} — {row['name']}
Original concept model for the independent school STEM curriculum. Not a vendor kit.

## Learning objective
{row['concept']+' — ' if row['concept'] else ''}{row['outcome']}

## Materials and concept design
{row['parts']}

## Files
- reference_visual.png: CAD-based view of the same model, not a photograph.
- assembly_concept.step: multi-solid concept assembly in millimetres.
- cad_manifest.json: part roles and local bounding box dimensions.
- printable_STL/: individual concept part meshes, not the external hardware envelopes.
- Code: {', '.join(codefiles) if codefiles else 'No required code; this is mechanical or hardwired.'}

## Setup and connections
{wiring}

## Software
{depends}
{'Copy kit.py and config.py plus main.py to the ESP32 filesystem using a MicroPython IDE. Edit project constants first; check all pin assignments for the specific board. If a second ESP32 is used, copy its transmitter program as main.py on that node.' if kind=='MicroPython' else 'Run the supplied desktop demo as described in the code and dependency notes.' if f else 'No programming is necessary.'}
{'Shared kit.py imports no desktop packages; optional peripheral dependencies are called only when needed. Install matching drivers for the target firmware; code is syntax-checked, not flashed or hardware tested.' if f else ''}

## Validation
- Separate printable parts and commercial hardware are conceptual. Fit the selected sensor/motor/fasteners, add mounts/guards/wiring as required, check overhangs and clearances, and revise CAD before manufacture.
- Test in a supervised low-voltage classroom environment; current limit and separate water from electronics. Do not expose young children to loose magnets, batteries or small parts.
- Prototype, record measurements, confirm code behavior and iterate against the learning objective. CAD assemblies may contain intentional overlaps/envelope approximations, not fully constrained mechanical designs.
"""
    if i in (67,68):
        readme += "\nTrain: cd code; python train_classifier.py PATH_TO_DATASET --output classifier.joblib. Then python camera_demo.py --model classifier.joblib. Use teacher-provided labels, independent samples, do not use results diagnostically. Only load the locally generated joblib model.\n"
    if i==67:readme += "\nFor an optional supervised servo gate demo: run sort_gate_console.py --port YOUR_TTL_PORT and send manual P/L commands after inspecting classifier output.\n"
    if i==66:readme += "\nDesktop: python voice_sender.py --model PATH_TO_VOSK_MODEL --robot-ip ESP32_IP. Receiver stops after command watchdog; no unrestricted autonomous motion.\n"
    if i==70:readme += "\nDesktop: python dashboard_subscriber.py --host LOCAL_BROKER_IP. Start broker first, give every ESP32 node a distinct NODE name.\n"
    if i==18:readme += "\nOptional: cd code; python demo.py sample.csv. Sample values are synthetic. Replace with teacher-recorded observations.\n"
    (dest/'README.md').write_text(readme)
    row.update(code_kind=kind,code_files=codefiles,dependencies=depends,wiring=wiring,stl_count=len(printed))
 (ROOT/'source'/'project_index.json').write_text(json.dumps(DATA,indent=2))
 with (ROOT/'Project_Index.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['ID','Project','Folder','STEP assembly','STL parts','Code type','Entry code files','Wiring / setup'])
    for r in DATA:w.writerow([r['id'],r['name'],'projects/'+r['dir'],'assembly_concept.step',r['stl_count'],r['code_kind'],'; '.join(r['code_files']),r['wiring']])
if __name__=='__main__':build()
