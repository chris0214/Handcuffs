# SPDX-License-Identifier: GPL-3.0-or-later
"""Contact bake for the linked irons rig. Coordinates are in world space."""
import bpy,numpy as np
from mathutils import Matrix,Vector,Quaternion
from .dynamics import solve
from .链条 import Net
from .款式 import names,desc
C=bpy.context
D=bpy.data
TAG='接触缓存'
def rig():
    return next(o for o in C.scene.objects if o.type=='ARMATURE' and 'linked_set' in o)
def guides():
    return [C.scene.objects['佩戴 · '+desc(k)] for k in names(rig()['linked_set'])]
def decomp(b):
    return np.array(b.matrix_world.to_quaternion().to_matrix(),dtype=float)
def sample(r,net):
    h=r['linked_set']
    loop=names(h)
    guides0=guides()
    rs=np.array([38.46]*2 if h==2 else [26.05,26.05,31.16,31.16])
    arm=np.array([(Vector(r['orig_'+k])-r.data.bones[k].head_local).x*1000 for k in loop])
    factors=np.array([o.get('铐体比例',1.) for o in guides0])
    if (factors<.65).any() or (factors>2.1).any():raise ValueError('比例请设在 0.65 至 2.10 之间')
    arm*=factors
    rs*=factors
    world=C.scene
    extra=[o for o in world.objects if o.get('附加胶囊',False)]
    snaps=[]
    for f in range(world.frame_start,world.frame_end+1):
        world.frame_set(f)
        W=np.stack([decomp(o) for o in guides0])
        pos=np.array([tuple(o.matrix_world.translation) for o in guides0])*1000
        cap=[]
        for o in guides0+extra:
            xyz=np.array(o.matrix_world.translation)*1000; offset=decomp(o)[:,2]*o['半长 mm']
            cap.append([*(xyz-offset),*(xyz+offset),o['半径 mm']])
        gap=rs-np.array(cap)[:len(loop),-1]-.55
        if gap.min()<0:raise ValueError('碰撞半径太大，超出闭合圈的有效半径。')
        plane=world.objects['反光底板']
        level=float(plane.matrix_world.translation.z)*1000
        if np.linalg.norm(decomp(plane)[:,2]-[0,0,1])>.001:raise ValueError('只支持水平反光底板')
        if min(pos[:,2]-world['滑动 mm']-level)<16:raise ValueError('第 %d 帧目标太低，请抬高佩戴点。'%f)
        snaps.append((pos,W,arm,gap,np.array(cap),level))
    # Integrate a damped twist around the guide axis. This does not drive the parent character.
    dt=1./(world.render.fps/world.render.fps_base)
    prev=snaps[0][1].copy()
    vel=np.zeros(len(loop))
    for _,W,*other in snaps:
        z=W[:,:,2]
        axis=prev[:,:,0]-z*np.sum(prev[:,:,0]*z,axis=1)[:,None]
        axis/=np.maximum(1.e-8,np.linalg.norm(axis,axis=1,keepdims=True))
        twist=np.arctan2(np.sum(np.cross(axis,W[:,:,0])*z,axis=1),np.sum(axis*W[:,:,0],axis=1))
        for step in range(6):
            vel+=(160*twist-(12+8*world['地面摩擦'])*vel)*(dt/6)
            twist-=vel*(dt/6)
        rot=W[:,:,0]*np.cos(twist)[:,None]-W[:,:,1]*np.sin(twist)[:,None]
        W[:,:,0]=rot;W[:,:,1]=np.cross(z,rot)
        prev=W.copy()
    return snaps
def kill():
    r=rig()
    for b in r.pose.bones:
        for c in list(b.constraints):
            if c.name==TAG:b.constraints.remove(c)
    for o in list(C.scene.objects):
        if o.get(TAG,False):
            a=o.animation_data.action if o.animation_data else None
            D.objects.remove(o,do_unlink=True)
            if a and not a.users:D.actions.remove(a)
    line=next(o for o in r.children if o.get('linkage'))
    line.hide_render=False;line.hide_set(False)
    C.scene['已烘焙']=False
    C.scene.frame_set(C.scene.frame_start)
def update_vis(on):
    s=C.scene;r=rig()
    for b in r.pose.bones:
        for c in b.constraints:
            if c.name==TAG:c.mute=not on
    for o in s.objects:
        if o.get(TAG,False) and o.type=='MESH':
            o.hide_render=not on;o.hide_set(not on)
    line=next(o for o in r.children if o.get('linkage'))
    line.hide_render=on;line.hide_set(on)
    s['预览物理']=on
    s.frame_set(s.frame_current)
def create(name,mesh=None):
    o=D.objects.new(name,mesh)
    D.collections[TAG].objects.link(o)
    o[TAG]=True
    if mesh is None:o.empty_display_size=.005;o.hide_set(True)
    o.hide_select=True
    return o
def bake_keys(obj,loc,rot):
    obj.rotation_mode='QUATERNION'
    prev=None
    for f,(a,M) in enumerate(zip(loc,rot),C.scene.frame_start):
        quat=Matrix(M).to_quaternion()
        if prev and prev.dot(quat)<0:quat.negate()
        obj.location=a*.001
        obj.rotation_quaternion=quat
        prev=quat
        obj.keyframe_insert('location',frame=f)
        obj.keyframe_insert('rotation_quaternion',frame=f)
    act=obj.animation_data.action
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for point in fc.keyframe_points:point.interpolation='LINEAR'
def bake():
    r=rig();s=C.scene;h=r['linked_set']
    if s.frame_end<=s.frame_start:raise ValueError('需要至少两帧')
    if list(r['config'])!=[r['脚间长度'],r['连接链长']]:raise ValueError('请先在链长面板应用参数')
    net=Net(h,*r['config'])
    frames=sample(r,net)
    result=solve(net,frames,s.render.fps/s.render.fps_base,s['地面摩擦'],s['运动阻尼'],s['滑动 mm'],int(s['子步']))
    errors=[x[3] for x in result]
    if max(errors)>1.0:
        raise ValueError('第 %d 帧链长或接触约束超限，请缩小间距、放慢运动或增加链长。'%(np.argmax(errors)+s.frame_start))
    if min(x[4] for x in result)<-.25:raise ValueError('链节地面误差过大，请增加子步或降低速度。')
    kill()
    if TAG not in D.collections:s.collection.children.link(D.collections.new(TAG))
    for i,k in enumerate(names(h)):
        target=create('解算 · '+desc(k))
        target.scale=(guides()[i].get('铐体比例',1.),)*3
        tilt=Matrix.Rotation(-.39 if h==0 else 0,3,'X')
        R=np.array(tilt@r.data.bones[k].matrix_local.to_3x3())
        bake_keys(target,[x[0][i] for x in result],[x[1][i]@R for x in frames])
        c=r.pose.bones[k].constraints.new('COPY_TRANSFORMS')
        c.name=TAG;c.target=target;c.owner_space='WORLD';c.target_space='WORLD'
    kinds=[net.kind[a] for a,b,l in net.cables]+([5,6] if h==0 else [])
    for i,k in enumerate(kinds):
        src=next(o for o in s.objects if o.name.startswith('原件 %d · '%k))
        part=create('链节 · %03d'%(i+1),src.data)
        bake_keys(part,[x[1][i] for x in result],[x[2][i] for x in result])
    s['已烘焙']=True
    s['最大节距误差 mm']=float(max(errors))
    update_vis(True)
    s.frame_set(s.frame_start)
    return result,frames
class CONTACT_OT_action(bpy.types.Operator):
    bl_idname='cuffs.contact'
    bl_label='接触与回放'
    bl_options={'REGISTER','UNDO'}
    op:bpy.props.StringProperty()
    def execute(self,context):
        s=context.scene
        try:
            if self.op=='bake':bake()
            elif self.op=='clear':kill()
            elif self.op=='toggle':update_vis(not s['预览物理'])
            elif self.op=='show':
                for o in s.objects:
                    if o.get('碰撞示意',False):
                        o.hide_render=not o.hide_render;o.hide_set(o.hide_render)
            elif self.op=='extra':
                o=D.objects.new('附加胶囊',None);s.collection.objects.link(o)
                o.empty_display_type='ARROWS';o.empty_display_size=.07;o.location=s.cursor.location
                o['附加胶囊']=True;o['半径 mm']=35.;o['半长 mm']=100.
            else:
                if context.mode=='POSE':bpy.ops.object.mode_set(mode='OBJECT')
                bpy.ops.object.select_all(action='DESELECT')
                target=rig() if self.op=='rig' else s.objects[self.op]
                if context.area and context.area.type=='VIEW_3D':context.space_data.overlay.show_overlays=True
                target.hide_set(False);target.select_set(True);context.view_layer.objects.active=target
                if self.op=='rig':bpy.ops.object.mode_set(mode='POSE')
            return {'FINISHED'}
        except Exception as exc:
            s.frame_set(s.frame_start)
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
class CONTACT_PT_bake(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='接触物理'
    bl_label='佩戴与链条碰撞'
    @classmethod
    def poll(cls,ctx):return '已烘焙' in ctx.scene
    def draw(self,context):
        s=context.scene;ui=self.layout
        def bt(row,op,title):row.operator('cuffs.contact',text=title).op=op
        ui.label(text='位置与旋转插帧后重新烘焙')
        row=ui.row(align=True)
        for o in guides():bt(row,o.name,o.name[-2:])
        row=ui.row(align=True);bt(row,'rig','骨骼');bt(row,'show','显示 / 隐藏替身')
        bt(ui,'extra','在游标处增加碰撞胶囊')
        o=context.object
        if o and '半径 mm' in o:
            if '铐体比例' in o:ui.prop(o,'["铐体比例"]',text='铐体比例')
            for k in ['半径 mm','半长 mm']:ui.prop(o,'["'+k+'"]',text=k)
        for k in ['地面摩擦','运动阻尼','滑动 mm','子步']:ui.prop(s,'["'+k+'"]',text=k)
        ui.label(text='范围 %d — %d'%(s.frame_start,s.frame_end))
        bt(ui,'bake','烘焙当前帧范围')
        if s['已烘焙']:
            row=ui.row(align=True)
            bt(row,'toggle','切回手动 K 帧' if s['预览物理'] else '回放烘焙')
            bt(row,'clear','清除烘焙')
            ui.label(text='改链长前请清除烘焙')
def register():
    for cls in (CONTACT_OT_action,CONTACT_PT_bake):
        old=getattr(bpy.types,cls.__name__,None)
        if old:bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
