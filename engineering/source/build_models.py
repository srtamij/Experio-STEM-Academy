"""Independent parametric concept kit models. Requires cadquery, numpy, matplotlib.
Run with Python from any directory; outputs per-project STEP, individual STL, PNG, manifests.
All dimensions mm; electronic components and non-printed items are envelope proxies only.
Do not manufacture without fitting actual parts and reviewing mechanical/electrical safety.
"""
from pathlib import Path
import json, math, re, sys, traceback, os
from functools import lru_cache
import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'source/catalogue.json').read_text())
BLUE='#2276b9'; TEAL='#19a99d'; ORANGE='#e89536'; YELLOW='#efc44e'; GREY='#657887'; DARK='#263442'; LIGHT='#dce6ea'; RED='#db5850'; GREEN='#70b35b'; WHITE='#f6f6f2'; PURPLE='#8867b9'
def box(w,l,h):return cq.Workplane('XY').box(w,l,h,centered=(True,True,False)).val()
def cyl(r,h):return cq.Workplane('XY').circle(r).extrude(h).val()
def tube(r,ri,h):return cq.Workplane('XY').circle(r).circle(ri).extrude(h).val()
def plate(w,l,h=3,holes=True):
    v=box(w,l,h)
    if holes:
        pts=[(x,y) for x in [-w/2+5,w/2-5] for y in [-l/2+5,l/2-5]]
        v=cq.Workplane('XY').newObject([v]).faces('>Z').workplane().pushPoints(pts).hole(3.2).val()
    return v
def wheel(r=24,t=9):return cq.Workplane('XY').circle(r).circle(1.7).extrude(t).val()
def ring(r=11,ri=4,h=4):return tube(r,ri,h)
def panel(w,l,h=3):return box(w,l,h)
def anglebar(w=16,l=28,h=25):
    v=box(w,l,3).fuse(box(w,3,h).translate((0,-l/2+1.5,0)))
    for dx in [-w/4,w/4]:
        v=v.cut(cyl(1.6,6).translate((dx,l/2-5,-1)))
        v=v.cut(cyl(1.6,8).rotate((0,0,0),(1,0,0),90).translate((dx,-l/2+4,h*.65)))
    return v
def tray(w,l,h=22):
    return box(w,l,h).cut(box(w-4,l-4,h).translate((0,0,2)))
def ramp(w,l,h):
    return cq.Workplane('YZ').polyline([(-l/2,0),(l/2,0),(l/2,h)]).close().extrude(w/2,both=True).val()
def triangle(w,l,h):
    return cq.Workplane('XY').polyline([(-w/2,-l/2),(w/2,-l/2),(-w/2,l/2)]).close().extrude(h).val()
def poly_ngon(n,r,h):return cq.Workplane('XY').polygon(n,2*r).extrude(h).val()
def ellipsoid(rx,ry,rz):
    # spherical proxy scaled with affine transform, only for visual refs; use sphere for robust export instead
    return cq.Workplane('XY').sphere(min(rx,ry,rz)).val()
class Model:
    def __init__(self):self.parts=[];self.n={}
    def add(self,name,shape,x=0,y=0,z=0,color=BLUE,rot=None,ref=False,c=None):
        if c is not None:color=c
        count=self.n.get(name,0)+1;self.n[name]=count;nm=name if count==1 else f'{name}_{count}'
        placed=shape
        if rot:
            for axis,a in rot:placed=placed.rotate((0,0,0),axis,a)
        placed=placed.translate((x,y,z))
        self.parts.append({'name':nm,'shape':shape,'placed':placed,'color':color,'ref':ref})
        return self
    def b(self,n,w,l,h,x=0,y=0,z=0,c=BLUE,rot=None,ref=False):return self.add(n,box(w,l,h),x,y,z,c,rot,ref)
    def cy(self,n,r,h,x=0,y=0,z=0,c=BLUE,rot=None,ref=False):return self.add(n,cyl(r,h),x,y,z,c,rot,ref)
    def base(self,w=150,l=120):return self.add('mounting_base',plate(w,l),c=GREY)
    def board(self,x=0,y=0,z=5):
        self.b('ESP32_board_reference',27,52,2,x,y,z,GREEN,ref=True)
        self.b('ESP32_module_reference',19,23,3,x,y+5,z+2,DARK,ref=True)
        self.b('USB_connector_reference',10,8,3,x,y-24,z+2,LIGHT,ref=True)
        return self
    def sensor(self,x=0,y=0,z=5,t='IR'):
        self.b(t+'_PCB_reference',24,15,2,x,y,z,GREEN,ref=True).cy(t+'_sensor_reference',3,6,x,y+4,z+2,DARK,ref=True);return self
    def led(self,x=0,y=0,z=4,c=RED):
        self.cy('LED_reference',3,6,x,y,z,c,ref=True);return self
    def motor(self,x=0,y=0,z=4):
        self.b('gearmotor_reference',22,38,20,x,y,z,YELLOW,ref=True)
        self.add('motor_mount',anglebar(24,32,12),x,y,z-2,BLUE)
        return self
    def servo(self,x=0,y=0,z=4):
        self.b('servo_reference',23,12,24,x,y,z,ORANGE,ref=True)
        self.cy('servo_horn_reference',8,2,x,y,z+24,WHITE,ref=True)
        self.add('servo_flange_bracket',plate(36,22,3),x,y,z-3,BLUE)
        return self
    def display(self,x=0,y=0,z=6):
        self.b('display_mount',48,28,3,x,y,z-3,BLUE)
        self.b('display_reference',42,22,4,x,y,z,DARK,ref=True)
        self.b('screen_reference',33,14,1,x,y,z+4,TEAL,ref=True);return self
    def upright(self,x=0,y=0,z=3,h=60,c=BLUE):return self.b('upright',8,10,h,x,y,z,c)
    def road(self,w=150,l=120):
        self.b('road_base',w,l,3,0,0,0,GREY)
        for y in range(-int(l/2)+14,int(l/2),24):self.b('lane_marking',4,12,.8,0,y,3,WHITE)
        return self
    def arm(self,x=0,y=0,z=3):
        self.cy('rotation_base',26,8,x,y,z,BLUE);self.cy('rotation_disk',20,8,x,y,z+8,DARK)
        self.servo(x,y,z+16)
        self.b('shoulder_link',9,15,45,x,y,z+35,TEAL,rot=None)
        self.b('elbow_link',10,43,9,x,y+18,z+78,BLUE)
        self.servo(x,y+39,z+78)
        self.b('gripper_palm',29,14,5,x,y+39,z+103,ORANGE)
        for dx in [-10,10]:self.b('gripper_jaw',5,27,7,x+dx,y+51,z+103,ORANGE)
        return self
def robot(m,kind='2WD',sensors=(),board=True):
    w,l=116,148
    m.add('chassis',plate(w,l,4),0,0,19,BLUE)
    ys=[-39,39] if kind=='4WD' else [0]
    for y in ys:
        for sx in [-1,1]:
            m.add('wheel',wheel(25,9),sx*63,y,25,DARK,rot=[((0,1,0),90 if sx==1 else -90)])
            m.motor(sx*43,y,6)
    if kind!='4WD':m.cy('caster_reference',7,19,0,-54,0,GREY,ref=True)
    if board:m.board(0,-20,23)
    m.b('battery_reference',52,28,17,0,27,23,DARK,ref=True)
    for i,t in enumerate(sensors):
        x=(i-(len(sensors)-1)/2)*30
        m.add('sensor_bracket',anglebar(28,20,15),x,62,23,TEAL)
        if t in ('ultrasonic','ToF'):
            m.b(t+'_PCB_reference',26,12,3,x,63,37,GREEN,ref=True)
            for dx in [-7,7]:m.cy(t+'_transducer_reference',5,4,x+dx,70,42,LIGHT,ref=True)
        else:m.sensor(x,60,27,t)
    return m
def house(m,x=0,y=0,z=3,w=66,l=58,h=38,green=False):
    color=TEAL if green else BLUE
    m.add('house_shell',tray(w,l,h),x,y,z,color)
    # door and windows shown as mountable inserts
    m.b('door_panel',17,3,25,x,y+l/2+1,z,GREY)
    for dx in [-w*.28,w*.28]:m.b('window_panel',13,2,12,x+dx,y+l/2+2,z+20,LIGHT)
    m.b('roof_panel',w+7,l/2+6,3,x,y-14,z+h,ORANGE if not green else GREEN,rot=[((1,0,0),20)])
    m.b('roof_panel',w+7,l/2+6,3,x,y+14,z+h,ORANGE if not green else GREEN,rot=[((1,0,0),-20)])
    return m
def tank(m,x,y,z=3,w=45,l=45,h=50):
    m.add('tank',tray(w,l,h),x,y,z,TEAL);m.b('water_level_reference',w-6,l-6,h*.47,x,y,z+2,'#75c9ef',ref=True);return m
def signal(m,x,y,z=3):
    m.cy('traffic_pole',4,58,x,y,z,GREY);m.b('traffic_light_case',16,12,37,x,y,z+32,DARK)
    for k,c in enumerate([GREEN,YELLOW,RED]):m.cy('signal_LED_reference',4,3,x,y+7,z+39+k*11,c,rot=[((1,0,0),-90)],ref=True)
    return m
def conveyor(m,x=0,y=0,z=3):
    m.b('conveyor_frame',100,44,5,x,y,z,BLUE)
    for dx in [-44,44]:
        m.cy('roller',7,40,x+dx,y-20,z+16,GREY,rot=[((1,0,0),-90)])
        for dy in [-21,21]:m.b('roller_support',8,5,23,x+dx,y+dy,z,TEAL)
    m.b('belt_reference',88,38,3,x,y,z+23,DARK,ref=True)
    m.b('sample_block',15,13,12,x-12,y,z+26,ORANGE)
    return m
def gate(m,x=0,y=0,z=3):
    m.servo(x,y,z);m.b('barrier_arm',60,6,5,x+28,y,z+27,ORANGE);return m
def pulley(m,x=0,y=0,z=3):
    m.add('pulley_wheel',ring(19,3,7),x,y,z,TEAL,rot=[((1,0,0),90)])
    m.cy('axle_reference',2.5,15,x,y-7,z,GREY,rot=[((1,0,0),-90)],ref=True)
    return m
def mk(i):
    m=Model()
    if i in (1,2,23,24):
        m.add('car_chassis',plate(72,118,4),0,0,15,BLUE)
        for y in [-39,39]:
            m.cy('axle_reference',1.6,96,-48,y,17,GREY,rot=[((0,1,0),90)],ref=True)
            for x in [-42,42]:m.add('wheel',wheel(19,7),x,y,18,DARK,rot=[((0,1,0),90 if x>0 else -90)])
        if i in (1,23):
            m.add('nozzle_holder',tube(10,6,12),0,-26,20,ORANGE,rot=[((1,0,0),90)])
            m.add('balloon_reference',cq.Workplane('XY').sphere(30).val(),0,0,47,YELLOW,ref=True)
            if i==23:m.b('front_ballast_tray',44,25,8,0,44,19,TEAL)
        else:
            m.b('magnet_holder',26,19,9,0,53,19,ORANGE);m.b('captured_magnet_reference',19,7,7,0,60,25,RED,ref=True)
            m.b('hand_magnet_holder',34,12,12,0,82,23,TEAL);m.b('magnet_reference',20,7,7,0,76,25,GREY,ref=True)
            if i==24:m.b('guide_track',105,182,3,0,0,-7,GREY)
    elif i==3:
        m.base(100,90);m.upright(-30,0,3,104);m.upright(30,0,3,104);m.b('top_crossbeam',78,13,10,0,0,103,BLUE);pulley(m,0,0,86)
        for x in [-13,13]:m.cy('cord_proxy',1,63,x,-8,20,DARK,ref=True)
        m.b('load_tray',32,25,8,13,-8,12,YELLOW)
    elif i==4:
        m.base(130,80);m.b('pencil_support',12,55,55,-48,0,3,BLUE)
        for x in [-24,24]:
            m.add('magnet_cradle',anglebar(24,26,27),x,0,3,TEAL)
            m.add('ring_magnet_reference',ring(12,4,5),x,0,31,GREY,rot=[((0,1,0),90)],ref=True)
        m.cy('pencil_reference',3.5,105,-52,0,39,YELLOW,rot=[((0,1,0),90)],ref=True)
    elif i==5:
        m.base(128,82);m.add('fulcrum',ramp(18,35,42),0,0,3,TEAL);m.b('balance_beam',112,13,6,0,0,45,BLUE)
        for x in [-48,48]:
            m.cy('cord_reference',1,32,x,0,13,DARK,ref=True);m.add('weight_tray',tray(27,25,5),x,0,8,ORANGE);m.cy('weight_reference',8,8,x,0,13,GREY,ref=True)
    elif i==6:
        m.base(190,138)
        # Seven pieces of a standard 80 mm square tangram, shown separated for inspection.
        a=80/math.sqrt(2);small=40/math.sqrt(2)
        para=cq.Workplane('XY').polyline([(-30,-10),(10,-10),(30,10),(-10,10)]).close().extrude(5).val()
        shapes=[(-60,32,triangle(a,a,5),BLUE),(8,32,triangle(a,a,5),ORANGE),(66,30,triangle(40,40,5),YELLOW),(-63,-38,triangle(small,small,5),TEAL),(-26,-38,box(small,small,5),PURPLE),(10,-38,triangle(small,small,5),RED),(59,-39,para,GREEN)]
        for j,(x,y,shape,c) in enumerate(shapes):m.add('tangram_piece',shape,x,y,3,c)
    elif i==7:
        m.base(64,54)
        shell=tray(37,34,105)
        for local_z,dy in [(12,16),(78,-16)]:
            shell=shell.cut(box(28,10,23).translate((0,dy,local_z)))
        m.add('periscope_tube',shell,0,0,3,BLUE)
        for z in (25,88):
            m.b('mirror_reference',28,29,1,0,0,z,LIGHT,rot=[((1,0,0),45)],ref=True)
            m.b('mirror_support',31,4,5,0,-13,z-10,TEAL)
        m.b('periscope_top_cap',37,34,3,0,0,108,TEAL)
    elif i==8:
        m.base(118,80);m.upright(-15,0,3,25);m.upright(15,0,3,25);m.b('lever_demo',80,13,6,0,0,29,BLUE,rot=[((0,1,0),-12)]);m.add('soft_ball_cup',tray(24,22,5),-38,0,20,TEAL);m.add('foam_ball_reference',cq.Workplane('XY').sphere(8).val(),-38,0,33,ORANGE,ref=True)
    elif i==9:
        m.base(136,78)
        for k in range(6):
            x=(k%3-1)*39;y=(k//3-.5)*34
            tile=box(30,27,5)
            for j in range(k+1):
                tile=tile.fuse(cyl(1.8,1.2).translate(((j%3-1)*7,(j//3-.5)*7,4.9)))
            m.add('domino_tile',tile,x,y,3,BLUE if k%2==0 else TEAL)
    elif i==10:
        m.add('ramp',ramp(72,135,30),c=GREY);m.b('walker_body',30,18,40,0,5,30,ORANGE,rot=[((1,0,0),12)]);m.b('walker_head',28,17,18,0,15,67,ORANGE)
        for x in [-9,9]:m.b('pivot_leg',7,28,11,x,0,23,TEAL,rot=[((1,0,0),12)]);m.cy('pivot_pin_reference',2,34,-17,4,37,GREY,rot=[((0,1,0),90)],ref=True)
    elif i==11:
        m.base(95,70);m.cy('balancing_stand',6,46,0,0,3,BLUE);m.b('bird_body',18,39,12,0,0,48,ORANGE)
        for s in [-1,1]:m.b('wing',55,24,5,s*29,0,52,TEAL,rot=[((0,1,0),s*12)]);m.cy('counterweight_reference',6,5,s*53,0,53,GREY,ref=True)
        m.add('beak',triangle(12,16,5),0,25,51,YELLOW)
    elif i==12:
        m.add('sorter_box',tray(105,88,56),c=BLUE)
        lid=box(105,88,4).cut(cyl(13,10).translate((-28,0,-2))).cut(box(22,22,10).translate((8,0,-2))).cut(triangle(22,26,10).translate((35,0,-2)))
        m.add('lid_with_openings',lid,0,0,57,TEAL);m.cy('round_block',11,17,-28,-24,61,ORANGE);m.b('square_block',20,20,15,7,-24,61,YELLOW);m.add('triangle_block',triangle(20,22,15),34,-24,61,PURPLE)
    elif i in (13,26):
        m.base(72,145);m.b('launch_guide',38,115,5,0,0,13,BLUE,rot=[((1,0,0),12)])
        for x in [-17,17]:m.b('guide_rail',5,115,9,x,0,17,TEAL,rot=[((1,0,0),12)])
        m.add('paper_airplane_reference',triangle(70,54,1),0,28,30,WHITE,ref=True);m.b('release_tab_demo',25,9,8,0,-45,15,ORANGE)
    elif i==14:
        m.add('soundbox',tray(75,115,28),0,-15,0,BLUE);m.b('neck',24,68,9,0,74,20,TEAL);m.b('bridge',60,8,7,0,-60,29,ORANGE)
        for x in [-12,-4,4,12]:m.cy('rubber_band_proxy',.8,144,x,-62,36,YELLOW,rot=[((1,0,0),-90)],ref=True)
    elif i==15:
        m.base(85,75);m.cy('lamp_pole',5,70,0,0,3,BLUE);m.add('lamp_shade',tube(26,22,25),0,0,65,TEAL);m.led(0,0,66,YELLOW);m.b('battery_reference',36,24,18,0,-22,3,GREY,ref=True);m.b('switch_mount',16,13,4,29,-20,3,ORANGE)
    elif i==16:
        m.add('bot_body',ring(30,15,9),0,0,45,BLUE)
        for a in [0,120,240]:
            x=28*math.cos(math.radians(a));y=28*math.sin(math.radians(a));m.add('pen_holder',tube(7,4.6,16),x,y,38,TEAL);m.cy('pen_reference',4,45,x,y,0,ORANGE,ref=True)
        m.motor(0,0,55);m.cy('eccentric_mass_proxy',7,5,8,0,79,GREY,ref=True)
    elif i==17:
        m.base(115,72);m.b('telegraph_key_support',20,30,14,-30,0,3,BLUE);m.b('key_lever',78,12,5,0,0,18,TEAL);m.cy('key_knob',11,9,32,0,23,ORANGE);m.led(0,-24,3);m.cy('buzzer_reference',11,5,-30,-24,3,DARK,ref=True)
    elif i==18:
        m.base(130,95);m.upright(-45,0,3,86);m.upright(45,0,3,86);m.b('crossbar',102,10,8,0,0,87,BLUE);m.cy('pendulum_proxy',1.6,54,0,0,34,GREY,ref=True);m.cy('pendulum_weight_reference',11,15,0,0,22,ORANGE,ref=True)
        m.b('paper_tray',92,40,4,0,27,3,TEAL);m.b('paper_proxy',84,35,.6,0,27,7,WHITE,ref=True);m.b('pen_reference',5,38,5,0,18,20,DARK,ref=True)
    elif i in (19,53):
        m.base(145,120);house(m,-20,-10,w=80,l=70,green=i==53);m.sensor(45,34,3,'PIR' if i==19 else 'humidity');m.led(25,40,3,YELLOW)
        if i==53:
            for x in [-45,-20,5]:m.add('planter',tray(18,35,10),x,38,3,GREEN)
            m.board(47,-27)
    elif i in (20,44,49,54):
        m.base(145,120);tank(m,-40,-18,w=49,l=54,h=60 if i!=49 else 34)
        m.b('pump_reference',22,33,24,17,-20,3,ORANGE,ref=True)
        m.b('pump_mount',36,43,3,17,-20,1,BLUE);m.upright(39,21,3,63);m.b('nozzle_support',35,9,7,25,21,61,TEAL);m.cy('nozzle_reference',4,17,11,21,48,GREY,ref=True)
        m.sensor(40,40,3,'IR' if i in (20,44) else 'level' if i==54 else 'soil')
        if i in (49,54):m.board(0,40);m.display(0,-45,6)
        if i==49:m.add('plant_tray',tray(48,44,14),0,22,3,GREEN)
    elif i==21:
        m.road();m.cy('streetlight_pole',4,73,-47,25,3,GREY);m.b('cantilever',32,7,5,-34,25,75,BLUE);m.b('lamp_housing',29,20,7,-17,25,74,DARK);m.led(-17,25,80,YELLOW);m.sensor(-45,-30,3,'LDR')
    elif i==22:
        m.b('walking_bot_body',50,66,28,0,0,40,BLUE);m.motor(0,0,69)
        for x in [-30,30]:
            for y in [-25,25]:
                m.b('linkage_leg',6,12,38,x,y,8,TEAL,rot=[((1,0,0),-12 if y>0 else 12)]);m.b('foot',12,28,5,x,y,0,ORANGE)
    elif i==25:
        m.base(135,86);m.add('actuator_mount',anglebar(28,48,18),-35,0,3,BLUE);m.add('actuator_mount',anglebar(28,48,18),35,0,3,TEAL)
        for x in [-35,35]:m.add('syringe_barrel_proxy',tube(9,7,52),x,-24,18,LIGHT,rot=[((1,0,0),-90)],ref=True);m.cy('plunger_proxy',4,30,x,6,18,ORANGE,rot=[((1,0,0),-90)],ref=True)
        m.b('linkage_platform',52,28,6,35,38,25,ORANGE)
    elif i==27:
        m.base(140,95);m.board(-35,0);m.motor(35,0,4);m.b('motor_driver_reference',23,27,4,0,25,4,GREEN,ref=True);m.cy('shaft_reference',2,18,35,18,15,LIGHT,rot=[((1,0,0),-90)],ref=True);m.add('wheel',wheel(25,9),35,34,15,DARK,rot=[((1,0,0),-90)])
    elif i in (28,29,31,32,33,34,35,36,57,58,66,69):
        sensor={28:['IR','IR','IR'],29:['ultrasonic'],31:[],32:[],33:['IR','ToF'],34:['environment'],35:['ToF'],36:['encoder'],57:[],58:['IMU'],66:['microphone'],69:['ToF','ToF']}[i]
        robot(m,'4WD' if i in (31,69) else '2WD',sensor)
        if i in (32,57,58,66):
            m.add('remote_case',tray(50,55,14),90,-25,0,TEAL);m.cy('control_knob',9,10,90,-25,15,ORANGE)
        if i==69:m.b('cargo_bin',62,35,18,0,-28,43,ORANGE)
    elif i in (30,38,43,52,61,62):
        m.base(135,100);m.board(-34,0);m.display(25,23);m.sensor(40,-23,3,{30:'multi_sensor',38:'temperature',43:'DS18B20',52:'BME280',61:'pH_EC',62:'current'}[i])
        m.add('electronics_case',tray(58,34,14),25,-22,3,BLUE)
        if i==61:
            m.add('sample_cup',tube(20,18,45),67,-27,3,TEAL);m.cy('probe_reference',3,50,67,-27,20,GREY,ref=True)
        if i==43:m.cy('probe_reference',3,65,67,-23,3,GREY,ref=True)
    elif i==37:
        m.base(140,130);m.arm(0,-20);m.board(-46,25);m.b('sample_block',19,19,18,25,46,3,ORANGE)
    elif i==39:
        m.base(155,125);m.arm(-35,-25);conveyor(m,14,36);m.board(45,-26)
    elif i==40:
        m.road(140,130);signal(m,-45,38);signal(m,45,-38);m.board(-35,-34)
    elif i in (41,42):
        m.add('panel_enclosure',tray(136 if i==42 else 65,94 if i==42 else 65,16),c=BLUE)
        if i==41:
            for x,y in [(-18,-18),(0,-18),(18,-18),(-18,18),(0,18),(18,18),(0,0)]:m.led(x,y,17,YELLOW)
            m.cy('pushbutton_reference',7,5,0,-27,17,RED,ref=True)
        else:
            for j in range(18):m.cy('button_reference',5,5,(j%6-2.5)*18,(j//6-1)*18,17,ORANGE,ref=True)
            for x,c in zip([-30,0,30],[BLUE,GREEN,RED]):m.led(x,37,17,c)
    elif i==45:
        m.add('bin_body',tray(74,74,85),0,0,0,BLUE);m.b('hinged_lid',80,80,4,0,-15,88,TEAL,rot=[((1,0,0),25)]);m.servo(40,25,65);m.sensor(0,-37,58,'ToF')
    elif i in (46,47):
        m.road(160,130);gate(m,-45,0)
        if i==46:
            for x in [-14,14]:m.b('rail',5,130,4,x,0,3,GREY)
            for y in range(-55,56,18):m.b('sleeper',42,5,3,0,y,3,DARK)
            signal(m,45,20)
        else:
            for x in [-49,49]:
                for y in [-39,39]:
                    m.b('parking_bay',36,49,1,x,y,3,WHITE);m.b('sensor_reference',8,5,4,x,y+18,4,GREEN,ref=True)
            m.display(42,-40,7)
    elif i==48:
        m.base(95,90);m.b('load_cell_reference',65,12,12,0,0,3,GREY,ref=True);m.b('scale_platform',83,59,5,0,0,21,TEAL);m.display(0,-32,8);m.b('weight_sample',24,24,17,0,4,26,ORANGE)
    elif i==50:
        m.base(115,95);m.servo(0,0,3);m.upright(0,0,28,38,BLUE);m.b('panel_frame',80,52,5,0,0,68,TEAL,rot=[((1,0,0),25)]);m.b('solar_panel_reference',73,45,2,0,0,72,DARK,rot=[((1,0,0),25)],ref=True)
        for x in [-34,34]:
            for y in [-17,17]:m.sensor(x,y,75,'LDR')
    elif i==51:
        m.base(125,90);m.upright(-38,-15,3,120);m.upright(38,-15,3,120);m.b('top_beam',92,11,7,0,-15,123,BLUE);m.add('lift_car',tray(48,42,30),0,-10,50,TEAL);m.cy('cable_proxy',1,43,0,-10,80,GREY,ref=True);m.motor(0,-15,128);m.display(0,33,4)
    elif i in (55,56):
        m.base(112,93);m.add('reader_case',tray(44,49,13),-28,15,3,BLUE);m.b('RFID_antenna_reference',35,40,2,-28,15,16,GREEN,ref=True);m.display(-24,-23)
        if i==55:m.b('RFID_card_reference',35,23,1,27,15,3,WHITE,ref=True)
        else:
            m.b('door_frame_left',7,13,75,32,28,3,TEAL);m.b('door_frame_right',7,13,75,75,28,3,TEAL);m.b('door_panel',40,4,69,53,28,7,ORANGE);m.servo(49,10,25)
    elif i==59:
        robot(m,'2WD',[]);m.b('GNSS_case',41,36,11,0,55,23,TEAL);m.b('GNSS_patch_reference',25,25,4,0,55,34,WHITE,ref=True)
    elif i==60:
        m.base(150,120)
        for x,y in [(-55,-40),(55,-40),(-55,40),(55,40)]:m.cy('beacon_case',13,8,x,y,3,TEAL);m.led(x,y,11,GREEN)
        m.add('tracker_case',tray(39,24,10),0,0,3,ORANGE);m.board(0,-24)
    elif i in (63,64,67):
        m.base(150,120);conveyor(m,-12,0);m.board(30,-42);m.sensor(28,25,6,'colour' if i==63 else 'IR' if i==64 else 'camera')
        if i in (63,67):
            m.servo(39,16,3);m.b('sorting_gate',34,5,5,40,22,29,ORANGE)
            for x,c in [(39,GREEN),(69,YELLOW)]:m.add('sorting_bin',tray(26,35,14),x,40,3,c)
    elif i in (65,68):
        m.base(145,110);m.upright(-36,-20,3,85);m.b('camera_bracket',40,18,6,-15,-20,78,BLUE)
        m.b('camera_case',30,23,12,0,-20,81,TEAL);m.cy('camera_lens_reference',8,7,0,-8,87,DARK,rot=[((1,0,0),-90)],ref=True)
        m.display(40,0)
        if i==68:m.add('sample_tray',tray(55,44,8),-14,30,3,GREEN);m.add('leaf_sample_reference',poly_ngon(6,23,1),-14,30,12,GREEN,ref=True)
        else:m.b('target_card_stand',50,7,35,0,34,3,ORANGE);m.cy('face_demo_target',14,1,0,38,26,YELLOW,rot=[((1,0,0),-90)])
    elif i==70:
        m.road(200,175);house(m,-60,43,w=61,l=50,h=33);house(m,63,-40,w=60,l=48,h=36,green=True);signal(m,-58,-36);gate(m,52,45);m.board(0,-56);m.sensor(62,32,3,'parking');m.b('small_vehicle',23,42,12,0,30,3,ORANGE)
    else:raise ValueError(i)
    return m

def safe(s):return re.sub('[^a-zA-Z0-9_]+','_',s)
def render(m,path):
    # Render actual tessellated placed solids, using directional shading and a perspective-independent view.
    from matplotlib.colors import to_rgb
    faces=[];colors=[]
    sun=np.array([-.45,-.55,1.]);sun/=np.linalg.norm(sun)
    allv=[]
    for a in m.parts:
        vs,ts=a['placed'].tessellate(.8,0.35)
        if not vs or not ts:continue
        v=np.array([q.toTuple() for q in vs]);allv.append(v)
        f=v[np.asarray(ts,dtype=int)]
        normals=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]);nn=np.linalg.norm(normals,axis=1);nn[nn==0]=1;normals/=nn[:,None]
        shade=.60+.40*np.maximum(0,normals@sun)
        c=np.array(to_rgb(a['color']))
        faces.extend(f);colors.extend(np.clip(c[None,:]*shade[:,None],0,1))
    vv=np.vstack(allv);mi=vv.min(axis=0);ma=vv.max(axis=0);span=ma-mi;center=(mi+ma)/2;size=max(span)*.55
    fig=plt.figure(figsize=(7,5.15),dpi=130,facecolor='#f4f8fa')
    ax=fig.add_subplot(111,projection='3d',computed_zorder=False);ax.set_facecolor('#f4f8fa')
    pc=Poly3DCollection(faces,facecolors=colors,edgecolors='none',linewidths=0,alpha=1,zsort='average')
    ax.add_collection3d(pc);ax.set_xlim(center[0]-size,center[0]+size);ax.set_ylim(center[1]-size,center[1]+size);ax.set_zlim(center[2]-size,center[2]+size)
    ax.set_box_aspect((1,1,1));ax.view_init(elev=25,azim=56);ax.set_proj_type('ortho');ax.set_axis_off()
    fig.subplots_adjust(left=0,right=1,top=1,bottom=0)
    fig.savefig(path,dpi=130,facecolor='#f4f8fa',bbox_inches='tight',pad_inches=.01);plt.close(fig)

def run_one(row):
    i=row['id'];dest=ROOT/'projects'/row['dir'];dest.mkdir(parents=True,exist_ok=True);partsdir=dest/'printable_STL';partsdir.mkdir(exist_ok=True)
    m=mk(i);manifest=[]
    # STEP is an assembled compound; keep engineering geometry separate from hardware reference envelopes.
    solids=[a['placed'] for a in m.parts]
    compound=cq.Compound.makeCompound(solids)
    cq.exporters.export(compound,str(dest/'assembly_concept.step'))
    for a in m.parts:
        s=a['shape']; b=s.BoundingBox()
        if not s.isValid():raise ValueError(f'invalid {i} {a["name"]}')
        fn=None
        if not a['ref']:
            fn='printable_STL/'+safe(a['name'])+'.stl'
            cq.exporters.export(s,str(dest/fn),tolerance=.12,angularTolerance=.15)
        manifest.append({'part':a['name'],'role':'hardware envelope / nonprinted reference' if a['ref'] else 'printable concept geometry, verify fit before printing','stl':fn,'bounding_box_mm':[round(x,2) for x in (b.xlen,b.ylen,b.zlen)]})
    render(m,dest/'reference_visual.png')
    (dest/'cad_manifest.json').write_text(json.dumps(manifest,indent=2))
    return (i,len(manifest),sum(bool(x['stl']) for x in manifest))
if __name__=='__main__':
    ids=[int(x) for x in sys.argv[1:]] if len(sys.argv)>1 else range(1,71)
    for row in DATA:
        if row['id'] not in ids:continue
        try:print('DONE',*run_one(row),flush=True)
        except Exception as e:print('FAIL',row['id'],e,flush=True);traceback.print_exc()
