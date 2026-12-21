"""School STEM examples / MicroPython (ESP32-S3).
Use project READMEs for wiring. Set safe mechanical limits; remove motor power during upload.
No mains or high-voltage experiments. All peripherals require appropriate voltage adaptation.
"""
import machine, time, json
from machine import Pin, PWM, ADC, I2C
def ms(): return time.ticks_ms()
def elapsed(s): return time.ticks_diff(ms(),s)
def clamp(x,a,b): return max(a,min(b,x))
def wait(n): time.sleep_ms(n)
def out(pin,value=0): return Pin(pin,Pin.OUT,value=value)
def inp(pin): return Pin(pin,Pin.IN,Pin.PULL_UP)
def active(pin): return pin.value()==0
def adc(pin):
    a=ADC(Pin(pin))
    try:a.atten(ADC.ATTN_11DB)
    except (AttributeError,ValueError):pass
    return a
def read(a):return a.read_u16()
def avg(a,n=8):return sum(read(a) for _ in range(n))//n
def pwm16(p,d):
    d=int(clamp(d,0,65535))
    try:p.duty_u16(d)
    except AttributeError:p.duty(int(d*1023/65535))
class Motor:
    """TB6612-style IN1, IN2, PWM, STBY externally asserted and common ground."""
    def __init__(self,a,b,p):
        self.a=out(a);self.b=out(b);self.p=PWM(Pin(p),freq=1000)
        self.drive(0)
    def drive(self,speed):
        speed=int(clamp(speed,-100,100))
        # Disable before changing direction.
        pwm16(self.p,0)
        self.a.value(speed>0);self.b.value(speed<0)
        pwm16(self.p,abs(speed)*65535//100)
    def stop(self):self.drive(0)
class Robot:
    def __init__(self):
        self.left=Motor(4,5,6);self.right=Motor(7,8,9)
    def drive(self,l,r):self.left.drive(l);self.right.drive(r)
    def stop(self):self.drive(0,0)
class Servo:
    def __init__(self,p,lo=20,hi=160):
        self.p=PWM(Pin(p),freq=50);self.lo=lo;self.hi=hi;self.angle=90
        self.set(90)
    def set(self,a):
        self.angle=int(clamp(a,self.lo,self.hi))
        # Nominal 1-2 ms pulse. Verify actual servo and mechanical end stops.
        pulse=1000+int(self.angle*1000/180)
        pwm16(self.p,pulse*65535//20000)
class Ranger:
    """Ultrasonic trig/echo. Use level conversion for a 5 V ECHO."""
    def __init__(self,t=13,e=14):
        self.t=out(t);self.e=Pin(e,Pin.IN)
    def cm(self):
        self.t.value(0);time.sleep_us(3);self.t.value(1);time.sleep_us(10);self.t.value(0)
        us=machine.time_pulse_us(self.e,1,25000)
        return None if us<0 else us/58.0
def i2c(sda=1,scl=2):return I2C(0,sda=Pin(sda),scl=Pin(scl),freq=100000)
def oled(bus):
    try:
        from ssd1306 import SSD1306_I2C
        return SSD1306_I2C(128,64,bus)
    except (ImportError,OSError):
        print('OLED unavailable; using serial output')
        return None
def show(display,*lines):
    print(' | '.join(str(x) for x in lines))
    if display:
        display.fill(0)
        for i,line in enumerate(lines[:7]):display.text(str(line)[:16],0,i*9)
        display.show()
def crc8(data):
    crc=0xff
    for b in data:
        crc^=b
        for _ in range(8):crc=((crc<<1)^0x31)&255 if crc&128 else (crc<<1)&255
    return crc
def sht31(bus,address=0x44):
    bus.writeto(address,b'\x24\x00');wait(20);d=bus.readfrom(address,6)
    if crc8(d[:2])!=d[2] or crc8(d[3:5])!=d[5]:raise ValueError('SHT31 CRC')
    t=(d[0]<<8)|d[1];h=(d[3]<<8)|d[4]
    return -45+175*t/65535,100*h/65535
class DS18:
    def __init__(self,p):
        import onewire,ds18x20
        self.d=ds18x20.DS18X20(onewire.OneWire(Pin(p)));self.roms=self.d.scan()
        if not self.roms:raise RuntimeError('No DS18B20 detected')
    def read(self):
        self.d.convert_temp();wait(750);return self.d.read_temp(self.roms[0])
class HX711:
    def __init__(self,data,clk):
        self.d=Pin(data,Pin.IN);self.c=out(clk)
    def raw(self):
        start=ms()
        while self.d.value():
            if elapsed(start)>1000:raise OSError('HX711 timeout')
            wait(1)
        val=0;state=machine.disable_irq()
        try:
            for _ in range(24):
                self.c.value(1);time.sleep_us(1);val=(val<<1)|self.d.value();self.c.value(0);time.sleep_us(1)
            self.c.value(1);time.sleep_us(1);self.c.value(0)
        finally:machine.enable_irq(state)
        return val-(1<<24) if val&(1<<23) else val
    def avg(self,n=8):return sum(self.raw() for _ in range(n))/n
class TCS34725:
    def __init__(self,bus,addr=0x29):
        self.bus=bus;self.a=addr
        self.reg(0x00,1);wait(4);self.reg(0x01,0xD5);self.reg(0x0F,1);self.reg(0x00,3);wait(120)
    def reg(self,r,v):self.bus.writeto_mem(self.a,0x80|r,bytes([v]))
    def rgb(self):
        d=self.bus.readfrom_mem(self.a,0x80|0x20|0x14,8)
        vals=[d[x]|d[x+1]<<8 for x in range(0,8,2)]
        return vals[1],vals[2],vals[3],vals[0]
class ADXL345:
    def __init__(self,bus,address=0x53):
        self.b=bus;self.a=address
        bus.writeto_mem(address,0x2D,b'\x08')
        bus.writeto_mem(address,0x31,b'\x08')
    def xyz(self):
        import struct
        d=self.b.readfrom_mem(self.a,0x32,6)
        return tuple(v*0.004 for v in struct.unpack('<hhh',d))
def wifi(ssid,password,timeout=15000):
    import network
    w=network.WLAN(network.STA_IF);w.active(True)
    if not ssid:raise ValueError('Set WIFI_SSID in config.py')
    if not w.isconnected():
        w.connect(ssid,password);start=ms()
        while not w.isconnected():
            if elapsed(start)>timeout:raise OSError('Wi-Fi connection timeout')
            wait(250)
    print('IP:',w.ifconfig()[0]);return w
def mqtt(client_id,host,port=1883):
    # Educational isolated lab broker only; configure TLS/auth for real deployments.
    from umqtt.simple import MQTTClient
    c=MQTTClient(client_id,host,port=port,keepalive=30);c.connect();return c
class BLECommands:
    """Simple custom BLE writable characteristic. Use a generic BLE GATT client.
    Demo local lab only: no pairing/auth; avoid controlling unsafe machinery.
    """
    def __init__(self,name='STEM_Robot'):
        import bluetooth
        self.ble=bluetooth.BLE();self.ble.active(True);self.ble.irq(self._irq)
        self.cmd=b'';self.connected=False
        service=bluetooth.UUID('6E400001-B5A3-F393-E0A9-E50E24DCCA9E')
        rx=bluetooth.UUID('6E400002-B5A3-F393-E0A9-E50E24DCCA9E')
        ((self.handle,),)=self.ble.gatts_register_services(((service,((rx,bluetooth.FLAG_WRITE|bluetooth.FLAG_WRITE_NO_RESPONSE),)),))
        self.name=name.encode()[:24];self.advertise()
    def advertise(self): self.ble.gap_advertise(200000,b'\x02\x01\x06'+bytes([len(self.name)+1,9])+self.name)
    def _irq(self,event,data):
        if event==1:self.connected=True
        elif event==2:self.connected=False;self.cmd=b'S';self.advertise()
        elif event==3:
            _,h=data
            if h==self.handle:self.cmd=bytes(self.ble.gatts_read(h))
    def get(self):
        v=self.cmd;self.cmd=b'';return v.strip().upper()
def drive_cmd(r,c,spd=32):
    if c==b'F':r.drive(spd,spd)
    elif c==b'B':r.drive(-spd,-spd)
    elif c==b'L':r.drive(-spd,spd)
    elif c==b'R':r.drive(spd,-spd)
    else:r.stop()
