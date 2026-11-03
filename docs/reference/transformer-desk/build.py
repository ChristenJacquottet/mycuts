"""Windows rebuild. Run with FreeCADCmd.exe; all lengths are mm.

Geometry checks are separate from structural approval. Actual hardware remains
unselected. No addons and no machine-specific paths are required.
"""
import csv
import json
import math
import os
import platform
import traceback
from pathlib import Path

import FreeCAD as A
import Part

ROOT = Path(__file__).resolve().parents[1]
PARAMS = [
    ('Width', '1650 mm', 'Overall width; hard maximum 1676.4 mm'),
    ('Depth', '650 mm', 'User confirmed'),
    ('Ply', '18 mm', 'MEASURE sheet; nominal 3/4 inch is not 18 mm'),
    ('Well', '110 mm', 'Floor top to lid underside'),
    ('Gap', '3 mm', 'Wood running gaps, before finish'),
    ('HingeY', '130 mm', 'Axis measured forward from back'),
    ('HingeZ', '3 mm', 'Axis above nominal top; match actual hinge'),
    ('OpenAngle', '0 deg', 'Change 0 to 82 degrees and recompute'),
    ('MaxAngle', '82 deg', 'Physical travel stop target'),
    ('MonitorW', '613 mm', 'Placeholder external body, NOT diagonal'),
    ('MonitorH', '365 mm', 'Placeholder external body'),
    ('MonitorT', '55 mm', 'Placeholder maximum body depth'),
    ('MonitorKg', '5', 'Each monitor without stand; assumed kg'),
    ('MonitorGap', '10 mm', 'Between monitor bodies'),
    ('MonitorY', '190 mm', 'Closed body rear edge from back'),
    ('Vesa', '100 mm', 'Set to actual 75 or 100 mm pattern'),
    ('Spacer', '5 mm', 'Non-compressible standoff envelope'),
    ('RailInset', '100 mm', 'Rail ends inset from table ends'),
    ('RailDepth', '70 mm', 'Two flat plywood load-spreading rails'),
    ('KeyboardH', '22 mm', 'Stored keyboard envelope; measure keys'),
    ('UpperY', '400 mm', 'Upper strut stud forward of hinge'),
    ('UpperZ', '-48 mm', 'Upper stud below hinge in lid coordinates'),
    ('LowerY', '60 mm', 'Lower stud forward of hinge'),
    ('LowerZ', '-108 mm', 'Lower stud below hinge'),
    ('StrutInset', '55 mm', 'Centreline from each end'),
    ('StrutCompressed', '335 mm', 'Provisional ball-centre limit; NOT an order spec'),
    ('StrutExtended', '515 mm', 'Provisional ball-centre limit; NOT an order spec'),
    ('StrutForce', '250', 'N per spring, exploratory value; buy after measurement'),
    ('Density', '600', 'kg/m3 plywood assumption'),
    ('FrameTop', '712 mm', 'Reference frame height, top of frame to ground'),
    ('FrameWidth', '1100 mm', 'Reference column centres; actual frame unknown'),
    ('FrameFootDepth', '600 mm', 'Reference footprint; not a selected frame'),
    ('EyeBehindFront', '220 mm', 'Assumed eye projection ahead of front toward user'),
]
DERIVED = [
    ('Slab', '=Well + 2*Ply'),
    ('InnerW', '=Width - 2*Ply'),
    ('MonitorX', '=(Width - 2*MonitorW - MonitorGap)/2'),
    ('BodyBackZ', '=-(2*Ply + Spacer)'),
    ('BodyFaceZ', '=BodyBackZ - MonitorT'),
    ('UY', '=UpperY*cos(OpenAngle) - UpperZ*sin(OpenAngle)'),
    ('UZ', '=UpperY*sin(OpenAngle) + UpperZ*cos(OpenAngle)'),
    ('StrutLength', '=sqrt((UY-LowerY)^2 + (UZ-LowerZ)^2)'),
]
COL = {'wood':(0.72,0.57,0.39), 'lid':(0.83,0.69,0.49),
       'screen':(0.08,0.12,0.16), 'steel':(0.36,0.39,0.43),
       'ref':(0.34,0.48,0.60), 'mount':(0.65,0.65,0.68)}
P = 'Params.'

def val(doc, alias):
    v = getattr(doc.Params, alias)
    return float(v.Value if hasattr(v, 'Value') else v)

def decorate(obj, role, color, density=None):
    obj.addProperty('App::PropertyString', 'Role', 'Design').Role = role
    if density is not None:
        obj.addProperty('App::PropertyFloat', 'DensityKgM3', 'Design').DensityKgM3 = density
    if getattr(obj, 'ViewObject', None):
        obj.ViewObject.ShapeColor = COL[color]
        obj.ViewObject.LineColor = (0.18,0.18,0.18)

def box(doc, group, name, dims, pos, role='fixed', color='wood'):
    o=doc.addObject('Part::Box',name)
    for prop,expr in zip(('Length','Width','Height','Placement.Base.x','Placement.Base.y','Placement.Base.z'),dims+pos):
        o.setExpression(prop,expr)
    group.addObject(o)
    decorate(o,role,color,600 if color in ('wood','lid') else None)
    return o

def global_shape(o):
    s=o.Shape.copy()
    s.Placement=o.getGlobalPlacement()
    return s

def make_doc():
    doc=A.newDocument('TransformerDeskWindows')
    sheet=doc.addObject('Spreadsheet::Sheet','Params')
    for col,txt in [('A','Parameter'),('B','Value'),('C','Meaning / assumption')]: sheet.set(col+'1',txt)
    for r,(name,value,note) in enumerate(PARAMS,2):
        sheet.set('A'+str(r),name); sheet.set('B'+str(r),'='+value if value.startswith('-') else value); sheet.setAlias('B'+str(r),name); sheet.set('C'+str(r),note)
    for r,(name,value) in enumerate(DERIVED,len(PARAMS)+2):
        sheet.set('A'+str(r),name); sheet.set('B'+str(r),value); sheet.setAlias('B'+str(r),name)
    sheet.setColumnWidth('A',175); sheet.setColumnWidth('B',120); sheet.setColumnWidth('C',440)
    doc.recompute()
    fixed=doc.addObject('App::Part','Fixed'); fixed.Label='01 Fixed box - sides NEVER lift'
    lid=doc.addObject('App::Part','Lid'); lid.Label='02 Rigid L lid - change Params.OpenAngle'
    hw=doc.addObject('App::Part','Hardware'); hw.Label='03 Mechanism envelopes - hardware provisional'
    ref=doc.addObject('App::Part','References'); ref.Label='04 Used electric frame and stored items - references'
    lid.Placement.Rotation=A.Rotation(A.Vector(1,0,0),0)
    lid.setExpression('Placement.Base.y',P+'HingeY')
    lid.setExpression('Placement.Base.z',P+'HingeZ')
    lid.setExpression('Placement.Rotation.Angle',P+'OpenAngle')
    box(doc,fixed,'Back',['Params.Width','Params.Ply','Params.Slab'],['0 mm','0 mm','-Params.Slab'])
    for name,x in [('SideL','0 mm'),('SideR','Params.Width-Params.Ply')]:
        box(doc,fixed,name,['Params.Ply','Params.Depth-2*Params.Ply-Params.Gap','Params.Well+Params.Ply-Params.Gap'],[x,'Params.Ply','-Params.Slab'])
    box(doc,fixed,'Floor',['Params.InnerW','Params.Depth-2*Params.Ply-Params.Gap','Params.Ply'],['Params.Ply','Params.Ply','-Params.Slab'])
    box(doc,fixed,'RearLedge',['Params.InnerW','Params.HingeY-Params.Ply','Params.Ply'],['Params.Ply','Params.Ply','-Params.Ply'])
    # Cleats support ledge without a routed joint. Body floats clear of them.
    box(doc,fixed,'LedgeCleat',['Params.InnerW','25 mm','25 mm'],['Params.Ply','Params.Ply','-(Params.Ply+25 mm)'])
    # Reinforce gas-spring bracket zones using square store-cut offcuts.
    for side,x in [('L','Params.Ply'),('R','Params.Width-2*Params.Ply')]:
        box(doc,fixed,'StudPad'+side,['Params.Ply','100 mm','70 mm'],[x,'Params.HingeY+Params.LowerY-50 mm','-Params.Slab+Params.Ply'])
    top=box(doc,lid,'LidTop',['Params.Width','Params.Depth-Params.HingeY-Params.Gap','Params.Ply'],['0 mm','Params.Gap','-(Params.Ply+Params.HingeZ)'],'moving','lid')
    box(doc,lid,'Apron',['Params.Width','Params.Ply','Params.Well+Params.Ply'],['0 mm','Params.Depth-Params.Ply-Params.HingeY','-(Params.Slab+Params.HingeZ)'],'moving','lid')
    for sign,name in [(-1,'RailRear'),(1,'RailFront')]:
        yc='Params.MonitorY+Params.MonitorH/2'+(' - ' if sign<0 else ' + ')+'Params.Vesa/2'
        box(doc,lid,name,['Params.Width-2*Params.RailInset','Params.RailDepth','Params.Ply'],['Params.RailInset',yc+'-Params.RailDepth/2-Params.HingeY','-(2*Params.Ply+Params.HingeZ)'],'moving','wood')
    # Two additional pads mount upper gas studs clear of monitor envelopes.
    for side,x in [('L','25 mm'),('R','Params.Width-85 mm')]:
        box(doc,lid,'UpperPad'+side,['60 mm','80 mm','Params.Ply'],[x,'Params.UpperY-40 mm','-(2*Params.Ply+Params.HingeZ)'],'moving','wood')
    for i,side in enumerate(('L','R')):
        xc='Params.MonitorX'+('' if not i else '+Params.MonitorW+Params.MonitorGap')
        mon=box(doc,lid,'Monitor'+side,['Params.MonitorW','Params.MonitorH','Params.MonitorT'],[xc,'Params.MonitorY-Params.HingeY','Params.BodyFaceZ-Params.HingeZ'],'moving','screen')
        mon.addProperty('App::PropertyFloat','MassKg','Design'); mon.setExpression('MassKg','Params.MonitorKg')
        # Eight positive bolted VESA connections, not gravity-release plates.
        for dx in (-1,1):
            for dy in (-1,1):
                c=doc.addObject('Part::Cylinder','VesaSpacer%s%s%s'%(side,'M' if dx<0 else 'P','M' if dy<0 else 'P'))
                c.Radius=7
                c.setExpression('Height','Params.Spacer')
                c.setExpression('Placement.Base.x',xc+'+Params.MonitorW/2'+(' - ' if dx<0 else ' + ')+'Params.Vesa/2')
                c.setExpression('Placement.Base.y','Params.MonitorY+Params.MonitorH/2'+(' - ' if dy<0 else ' + ')+'Params.Vesa/2-Params.HingeY')
                c.setExpression('Placement.Base.z','Params.BodyBackZ-Params.HingeZ')
                lid.addObject(c); decorate(c,'moving','mount')
    # Hinge is an uncut 48-inch reference, centred. Not a capacity claim.
    for name,group,y,z,role in [
        ('HingeFixed',hw,'Params.HingeY-19 mm','0 mm','hinge_contact'),
        ('HingeMoving',lid,'Params.Gap','-Params.HingeZ','hinge_contact')]:
        box(doc,group,name,['1219.2 mm','16 mm','1.5 mm'],['(Params.Width-1219.2 mm)/2',y,z],role,'steel')
    pin=doc.addObject('Part::Cylinder','HingePin');pin.Radius=2;pin.Height=1219.2
    pin.Placement.Rotation=A.Rotation(A.Vector(0,0,1),A.Vector(1,0,0))
    for k,v in [('x','(Params.Width-1219.2 mm)/2'),('y','Params.HingeY'),('z','Params.HingeZ')]: pin.setExpression('Placement.Base.'+k,v)
    hw.addObject(pin);decorate(pin,'hinge_contact','steel')
    for side,x in [('L','Params.StrutInset'),('R','Params.Width-Params.StrutInset')]:
        spring=doc.addObject('Part::Cylinder','StrutEnvelope'+side)
        spring.Radius=10
        spring.setExpression('Height','Params.StrutLength')
        spring.Placement.Rotation=A.Rotation(A.Vector(1,0,0),1)
        spring.setExpression('Placement.Rotation.Angle','-acos((Params.UZ-Params.LowerZ)/Params.StrutLength)')
        for k,v in [('x',x),('y','Params.HingeY+Params.LowerY'),('z','Params.HingeZ+Params.LowerZ')]: spring.setExpression('Placement.Base.'+k,v)
        hw.addObject(spring);decorate(spring,'strut_envelope','steel')
    # Storage envelopes: remove mic clamp + camera before closing unless retested.
    box(doc,ref,'Keyboard',['450 mm','150 mm','Params.KeyboardH'],['(Params.Width-450 mm)/2','410 mm','-(Params.Well+Params.Ply)'],'storage','ref')
    box(doc,ref,'PowerStrip',['330 mm','40 mm','35 mm'],['(Params.Width-330 mm)/2','70 mm','-65 mm'],'fixed','ref')
    for side,x in [('L','(Params.Width-Params.FrameWidth)/2'),('R','(Params.Width+Params.FrameWidth)/2')]:
        box(doc,ref,'FrameFoot'+side,['90 mm','Params.FrameFootDepth','35 mm'],[x+'-45 mm','(Params.Depth-Params.FrameFootDepth)/2','-(Params.Slab+Params.FrameTop)'],'frame_reference','steel')
        box(doc,ref,'ElectricColumn'+side,['70 mm','70 mm','Params.FrameTop-35 mm'],[x+'-35 mm','Params.Depth/2-35 mm','-(Params.Slab+Params.FrameTop)+35 mm'],'frame_reference','steel')
        box(doc,ref,'FrameArm'+side,['70 mm','450 mm','25 mm'],[x+'-35 mm','100 mm','-Params.Slab-25 mm'],'frame_reference','steel')
    box(doc,ref,'FrameCrossbeam',['Params.FrameWidth','60 mm','50 mm'],['(Params.Width-Params.FrameWidth)/2','Params.Depth/2-30 mm','-Params.Slab-50 mm'],'frame_reference','steel')
    doc.recompute()
    return doc

def set_param(doc,name,value):
    doc.Params.set(doc.Params.getCellFromAlias(name),str(value));doc.recompute()

def validate_state(doc):
    for o in doc.Objects:
        assert not any(s in str(o.State) for s in ('Invalid','Error')), (o.Name,str(o.State))
        if hasattr(o,'Shape') and o.TypeId not in ('App::Part',):
            assert not o.Shape.isNull(),o.Name+' null shape'
            assert o.Shape.isValid(),o.Name+' invalid shape'

def check_collisions(doc):
    moving=[o for o in doc.Objects if getattr(o,'Role','')=='moving']
    fixed=[o for o in doc.Objects if getattr(o,'Role','') in ('fixed','storage')]
    count=0
    for m in moving:
        ms=global_shape(m)
        for f in fixed:
            fs=global_shape(f);count+=1
            if ms.BoundBox.intersect(fs.BoundBox):
                v=ms.common(fs).Volume
                assert v<0.01, 'Collision %s / %s: %.4f mm3 angle %s'%(m.Name,f.Name,v,doc.Params.OpenAngle)
    # Test every fixed pair and every moving pair too; intentional contacts are zero-volume.
    for group in (moving,fixed):
        for i,a in enumerate(group):
            for b in group[i+1:]:
                sa,sb=global_shape(a),global_shape(b);count+=1
                if sa.BoundBox.intersect(sb.BoundBox):
                    assert sa.common(sb).Volume<0.01,'Same-group overlap '+a.Name+'/'+b.Name
    # Spring bodies omit 15 mm at each ball mount to allow intended brackets.
    for side in ('L','R'):
        obj=doc.getObject('StrutEnvelope'+side)
        tip=obj.getGlobalPlacement().multVec(A.Vector(0,0,obj.Height.Value))
        assert abs(tip.y-val(doc,'HingeY')-val(doc,'UY'))<1e-6,'Spring Y orientation'
        assert abs(tip.z-val(doc,'HingeZ')-val(doc,'UZ'))<1e-6,'Spring Z orientation'
        start=obj.getGlobalPlacement().multVec(A.Vector(0,0,15))
        direction=obj.getGlobalPlacement().Rotation.multVec(A.Vector(0,0,1))
        shaft=Part.makeCylinder(10,obj.Height.Value-30,start,direction)
        for f in moving+fixed:
            if f.Name in ('UpperPad'+side,'StudPad'+side):continue
            count+=1
            if shaft.BoundBox.intersect(global_shape(f).BoundBox):
                assert shaft.common(global_shape(f)).Volume<0.01,'Strut collision '+side+'/'+f.Name
    return count

def mechanics(doc,angle):
    theta=math.radians(angle); mass=0; torque=0
    for o in doc.Objects:
        if getattr(o,'Role','')!='moving':continue
        kg=getattr(o,'MassKg',o.Shape.Volume*val(doc,'Density')/1e9 if hasattr(o,'DensityKgM3') else 0.05)
        kg=float(kg);mass+=kg
        cy=global_shape(o).CenterOfMass.y-val(doc,'HingeY')
        torque+=kg*9.80665*cy/1000
    uy,uz,ly,lz=[val(doc,a) for a in ('UY','UZ','LowerY','LowerZ')]
    length=math.hypot(uy-ly,uz-lz)
    arm=(uy*(uz-lz)-uz*(uy-ly))/length/1000
    front=(val(doc,'Depth')-val(doc,'HingeY'))*math.cos(theta)+val(doc,'HingeZ')*math.sin(theta)
    force=val(doc,'StrutForce')
    return dict(angle=angle,moving_mass_kg=mass,gravity_Nm=torque,length_mm=length,
                spring_arm_m=arm,neutral_force_per_spring_N=torque/(2*arm),
                tangential_hand_kgf=(torque-2*force*arm)/(math.hypot(val(doc,'Depth')-val(doc,'HingeY'),val(doc,'HingeZ'))/1000)/9.80665,
                vertical_hand_kgf=(torque-2*force*arm)/(front/1000)/9.80665,
                unassisted_vertical_hand_kgf=torque/(front/1000)/9.80665)

def run_checks(doc):
    validate_state(doc)
    assert val(doc,'Width')<=66*25.4,'66 inch width limit'
    assert abs(val(doc,'Depth')-650)<0.001,'Confirmed depth changed'
    assert val(doc,'MonitorX')>val(doc,'StrutInset')+35,'Monitor side clearance'
    assert val(doc,'MonitorY')+val(doc,'MonitorH')<val(doc,'Depth')-val(doc,'Ply')-val(doc,'Gap'),'Monitor/apron clearance'
    clearance=val(doc,'BodyFaceZ')+val(doc,'Well')+val(doc,'Ply')-val(doc,'KeyboardH')
    assert clearance>=10-1e-6,'Less than 10 mm above stored keyboard'
    rows=[];pairs=0;minback=1e6
    for angle in range(83):
        set_param(doc,'OpenAngle',str(angle)+' deg')
        # Explicitly prove the expression updates a real parent transform.
        actual=doc.Lid.Placement.Rotation.multVec(A.Vector(0,1,0))
        assert abs(actual.z-math.sin(math.radians(angle)))<1e-8,'Lid rotation expression did not update'
        validate_state(doc);pairs+=check_collisions(doc)
        if angle%10==0:print('SWEEP_PASS %d degrees'%angle,flush=True)
        row=mechanics(doc,angle);rows.append(row)
        assert row['length_mm']>=val(doc,'StrutCompressed')+5,'Compressed end-stop clearance'
        assert row['length_mm']<=val(doc,'StrutExtended')-5,'Extended end-stop clearance'
        minback=min(minback,min(global_shape(o).BoundBox.YMin for o in doc.Objects if getattr(o,'Role','')=='moving'))
    # Perturb plywood thickness, width and angle; verify real downstream geometry.
    set_param(doc,'OpenAngle','0 deg');set_param(doc,'Width','1600 mm');set_param(doc,'Ply','19 mm')
    assert abs(doc.Floor.Length.Value-1562)<1e-7
    assert abs(doc.Apron.Height.Value-129)<1e-7
    assert abs(doc.MonitorL.Placement.Base.z-(-101))<1e-7
    check_collisions(doc)
    set_param(doc,'Width','1650 mm');set_param(doc,'Ply','18 mm');set_param(doc,'OpenAngle','82 deg')
    screen=global_shape(doc.MonitorL).CenterOfMass
    screen_front=doc.MonitorL.getGlobalPlacement().multVec(A.Vector(val(doc,'MonitorW')/2,val(doc,'MonitorH')/2,0))
    # Geometry-derived distance to the front face at eye height is a horizontal assumption.
    openmetrics=dict(minimum_back_y_mm=minback,keyboard_clearance_mm=clearance,
         screen_centre_height_above_floor_mm=screen.z+val(doc,'Slab')+val(doc,'FrameTop'),
         horizontal_eye_to_screen_centre_mm=val(doc,'Depth')+val(doc,'EyeBehindFront')-screen.y,
         horizontal_eye_to_glass_centre_mm=val(doc,'Depth')+val(doc,'EyeBehindFront')-screen_front.y,
         floor_height_mm=val(doc,'FrameTop')+val(doc,'Ply'),
         closed_top_height_at_same_frame_setting_mm=val(doc,'FrameTop')+val(doc,'Slab'))
    with open(ROOT/'checks'/'mechanism-sweep.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    report=dict(status='PASS_GEOMETRY_NOT_STRUCTURAL_CERTIFICATION',platform=platform.platform(),
        freecad_version=A.Version(),sweep_angles=83,step_degrees=1,pair_checks=pairs,
        volume_tolerance_mm3=0.01,closed=rows[0],open=rows[-1],metrics=openmetrics,
        exclusions=['Hinge leaves/pin intentional joints are reference envelopes',
        'Ball bracket and screw detail must match selected hardware',
        'No structural FEA, proof load, stability certification, cable-flex simulation or actual hardware fit'],
        unresolved=['Monitor envelope, weight and VESA screw engagement','Frame support/attachment and minimum height',
        'Selected hinge load capacity and geometry','Gas spring product force curve and physical lock-open supports'])
    (ROOT/'checks'/'verification.json').write_text(json.dumps(report,indent=2))
    return report

def export_cutlist(doc):
    parts=[('LidTop',1,'A','Lid top'),('Apron',1,'A','Moving front apron'),('Back',1,'A','Fixed back'),
           ('SideL',2,'A','Fixed sides'),('RearLedge',1,'A','Fixed ledge'),('Floor',1,'B','Working floor'),
           ('RailRear',2,'B','VESA load-spreading rails'),('StudPadL',2,'B','Fixed stud doubler'),
           ('UpperPadL',2,'B','Upper stud doubler')]
    rows=[]
    for name,qty,sheet,label in parts:
        o=doc.getObject(name);d=sorted([o.Length.Value,o.Width.Value,o.Height.Value],reverse=True)
        rows.append(dict(part=name,description=label,quantity=qty,sheet=sheet,length_mm=d[0],width_mm=d[1],thickness_mm=d[2],
                         length_in=round(d[0]/25.4,4),width_in=round(d[1]/25.4,4)))
    with open(ROOT/'cutlist'/'store-cut-list.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return rows

def render_svg(doc,path):
    # Orthographic vector view of actual kernel solids, no external renderer.
    polygons=[]
    for o in doc.Objects:
        if o.TypeId=='App::Part' or not hasattr(o,'Role'):continue
        s=global_shape(o)
        verts,tris=s.tessellate(4)
        color=COL['screen' if o.Name.startswith('Monitor') else 'steel' if o.Role in ('frame_reference','strut_envelope','hinge_contact') else 'ref' if o.Role=='storage' else 'wood']
        for tri in tris:
            pts=[verts[i] for i in tri]
            depth=sum(p.x+p.y+p.z*1.4 for p in pts)/3
            projected=[(0.866*(p.x-p.y),0.35*(p.x+p.y)-0.87*p.z) for p in pts]
            n=(pts[1]-pts[0]).cross(pts[2]-pts[0]);n.normalize()
            shade=0.65+0.3*abs(n.z)+0.05*abs(n.x)
            fill='#'+''.join('%02x'%int(255*c*shade) for c in color)
            polygons.append((depth,projected,fill))
    points=[p for _,ps,_ in polygons for p in ps]
    xmin,xmax=min(p[0] for p in points)-80,max(p[0] for p in points)+80
    ymin,ymax=min(p[1] for p in points)-80,max(p[1] for p in points)+80
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="%g %g %g %g">'%(xmin,ymin,xmax-xmin,ymax-ymin),'<rect x="%g" y="%g" width="%g" height="%g" fill="#f5f3ee"/>'%(xmin,ymin,xmax-xmin,ymax-ymin)]
    for _,ps,fill in sorted(polygons,key=lambda x:x[0]):
        out.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.35"/>'%(' '.join('%g,%g'%p for p in ps),fill,fill))
    out.append('</svg>');path.write_text('\n'.join(out))

def main():
    for d in ('cad','checks','cutlist','docs'): (ROOT/d).mkdir(exist_ok=True)
    doc=make_doc()
    report=run_checks(doc)
    export_cutlist(doc)
    set_param(doc,'OpenAngle','82 deg');doc.recompute();render_svg(doc,ROOT/'docs'/'open.svg');doc.saveAs(str(ROOT/'cad'/'transformer-desk-open.FCStd'))
    set_param(doc,'OpenAngle','0 deg');doc.recompute();doc.saveAs(str(ROOT/'cad'/'transformer-desk-closed.FCStd'))
    render_svg(doc,ROOT/'docs'/'closed.svg')
    print('DESK_BUILD_PASS '+json.dumps(report))
    A.closeDocument(doc.Name)

# Use scripts/run_build.py as the executable entrypoint.
