# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional HC06 pose controls. The rig, constraints and animation work without this module."""
bl_info={'name':'双轴板铐姿态控制','author':'HC06','version':(1,0,0),'blender':(4,5,0),
         'location':'3D View > N > 骨骼控制','category':'Rigging','description':'在姿态模式操控板铐，调整尺寸和插帧'}
import bpy
from math import floor,radians
from bpy.props import EnumProperty, StringProperty, FloatProperty, IntProperty

def is_rig(o):
    return o is not None and o.type=='ARMATURE' and o.get('hc06_revision')==3 and o.pose and all(x in o.pose.bones for x in ('Master','Fold','Bow.L','Bow.R','Lock.L','Lock.R'))

def current(c):
    ob=c.active_object
    if is_rig(ob):return ob
    if ob and is_rig(ob.parent):return ob.parent
    if ob is None or c.mode=='OBJECT':
        found=[a for a in c.view_layer.objects if is_rig(a) and a.visible_get()]
        if len(found)==1:return found[0]
    return None

def get_scale(o):
    return o.pose.bones['Master'].scale.x if is_rig(o) else 1.

def maybe_key(p,path,index=-1):
    sc=bpy.context.scene
    if sc and sc.tool_settings.use_keyframe_insert_auto:
        p.keyframe_insert(path,index=index,frame=sc.frame_current,group=p.name)

def change_size(o,val):
    if not is_rig(o):return
    p=o.pose.bones['Master']
    p.scale=(val,)*3
    maybe_key(p,'scale')
    o.update_tag()

def read_slot(p):
    step=p.id_data.get('hc06_step',.003)
    return max(0,min(13,floor(p.location.x/step+.5)))
def get_slot(p):return read_slot(p)-1
def set_slot(p,n):
    if not p.name.startswith('Lock.') or not is_rig(p.id_data):return
    p.location.x=p.id_data['hc06_step']*(max(-1,min(12,n))+1)
    maybe_key(p,'location',0)
    p.id_data.update_tag()

def pick(c,ob,name):
    if c.active_object!=ob or c.mode!='POSE':
        if c.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
        for t in c.selected_objects:t.select_set(False)
        c.view_layer.objects.active=ob
        ob.select_set(True)
        bpy.ops.object.mode_set(mode='POSE')
    for p in ob.pose.bones:
        target=p if hasattr(p,'select') else p.bone
        target.select=(p.name==name)
    ob.data.bones.active=ob.data.bones[name]
    ob.show_in_front=True
    if c.area and c.area.type=='VIEW_3D':
        c.space_data.overlay.show_bones=True
        c.space_data.overlay.show_overlays=True

def key_pose(a,f):
    for p in a.pose.bones:
        k=p.name
        if k in ('Master','Keys'):
            for path in ('location','rotation_euler','scale') if k=='Master' else ('location','rotation_euler'):
                p.keyframe_insert(path,frame=f,group=k)
        elif k.startswith('Lock.'):p.keyframe_insert('location',index=0,frame=f,group=k)
        elif k.startswith('Bow.') or k=='Fold':p.keyframe_insert('rotation_euler',index=2,frame=f,group=k)

def angle(b,n):
    b.rotation_euler.z=radians(n)
    maybe_key(b,'rotation_euler',2)

class HC06_OT_control(bpy.types.Operator):
    bl_idname='hc06.control'
    bl_label='板铐姿态'
    bl_options={'REGISTER','UNDO'}
    task: StringProperty(default='pick')
    target: StringProperty(default='Master')
    value: IntProperty(default=0)
    tip: StringProperty(default='切换控制骨',options={'SKIP_SAVE'})
    @classmethod
    def description(cls,context,props):return props.tip or '板铐姿态控制'
    @classmethod
    def poll(cls,c):return c.mode in {'OBJECT','POSE'} and current(c) is not None
    def execute(self,c):
        a=current(c)
        if not a:return {'CANCELLED'}
        bones=a.pose.bones
        if self.task=='pick':
            if self.target not in bones:return {'CANCELLED'}
            pick(c,a,self.target)
        elif self.task=='key':
            key_pose(a,c.scene.frame_current)
            self.report({'INFO'},'已在第 %d 帧记录整副板铐的骨骼姿态'%c.scene.frame_current)
        elif self.task=='fold':
            angle(bones['Fold'],self.value)
        elif self.task in {'open','close','release','reset'}:
            for suffix in ('LR' if self.task=='reset' else self.target):
                if suffix not in 'LR':continue
                lever=bones['Lock.'+suffix]
                bow=bones['Bow.'+suffix]
                if self.task!='release':angle(bow,64 if self.task=='open' else 0)
                set_slot(lever,0 if self.task=='close' else -1)
            if self.task=='reset':angle(bones['Fold'],0)
        else:return {'CANCELLED'}
        a.update_tag()
        c.view_layer.update()
        for win in c.window_manager.windows:
            for area in win.screen.areas:
                if area.type=='VIEW_3D':area.tag_redraw()
        return {'FINISHED'}

def btn(row,name,task,target='Master',val=0,tip='',icon='NONE',depress=False):
    op=row.operator('hc06.control',text=name,icon=icon,depress=depress)
    op.task=task;op.target=target;op.value=val;op.tip=tip or name
    return op

class HC06_PT_rig(bpy.types.Panel):
    bl_idname='HC06_PT_rig'
    bl_label='双轴板铐控制'
    bl_category='骨骼控制'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_order=0
    @classmethod
    def poll(cls,c):return c.mode in {'POSE','OBJECT'} and current(c) is not None
    def draw(self,c):
        a=current(c);p=a.pose.bones;layout=self.layout
        layout.use_property_split=False;layout.use_property_decorate=False
        if c.mode!='POSE' or c.active_object!=a:
            r=layout.row();r.scale_y=1.35
            btn(r,'进入姿态模式','pick',icon='ARMATURE_DATA',tip='选中 HC06_Rig 并进入姿态模式')
            return
        active=a.data.bones.active
        name=active.name if active else ''
        def select(row,k,txt):
            btn(row,txt,'pick',k,tip='选中 '+k+' 控制骨',depress=k==name)
        main=layout.column(align=True)
        r=main.row(align=True);r.scale_y=1.15
        for k,t in [('Master','整体'),('Bow.L','左环'),('Bow.R','右环'),('Fold','折叠')]:select(r,k,t)
        r=main.row(align=True)
        select(r,'Lock.L','左滑块');select(r,'Lock.R','右滑块')
        if 'Keys' in p:select(r,'Keys','钥匙')
        hints={'Master':'G 移动    R 旋转    S 等比缩放','Fold':'R 折叠     Alt R 展平','Keys':'G 移动钥匙    R 旋转'}
        msg=hints.get(name,'G 左右拖动     Alt G 解锁' if name.startswith('Lock.') else 'R 转动铐环     Alt R 归零')
        if name.startswith('Bow.') and read_slot(p['Lock.'+name[-1]]):msg='当前已锁定，先点解锁再按 R'
        layout.label(text=msg,icon='BONE_DATA')
        main=layout.column(align=True)
        r=main.row(align=True);r.scale_y=1.2
        r.prop(a,'hc06_uniform',text='整体倍率',slider=True)
        r=main.row(align=True)
        r.prop(p['Fold'],'rotation_euler',index=2,text='铰链折叠')
        r=main.row(align=True)
        for txt,v in [('展平',0),('90°',90),('对折',180)]:btn(r,txt,'fold',val=v,tip='设置铰链为 %d°'%v)
        layout.separator(factor=.75)
        r=layout.row(align=True);r.scale_y=1.24
        btn(r,'双侧张开','open','LR',icon='UNLOCKED',tip='两侧解锁后张开至 64°')
        btn(r,'双侧扣合','close','LR',icon='LOCKED',tip='两侧扣合到 0 档')
        for k,txt in [('L','左铐'),('R','右铐')]:
            box=layout.box();l=p['Lock.'+k];b=p['Bow.'+k]
            n=read_slot(l)-1;engaged=n>=0
            r=box.row(align=True)
            r.label(text=txt,icon='LOCKED' if engaged else 'UNLOCKED')
            if engaged:btn(r,'解锁','release',k,tip='恢复该侧原来的自由角度')
            else:btn(r,'扣合','close',k,tip='关闭并锁定在 0 档')
            btn(r,'张开','open',k,tip='解除锁定并张开至 64°')
            col=box.column(align=True)
            if engaged:
                col.prop(l,'hc06_slot',text='收紧档',slider=True)
            else:col.prop(b,'rotation_euler',index=2,text='开合角')
        r=layout.row(align=True);r.scale_y=1.22
        btn(r,'整副插帧','key',icon='KEY_HLT',tip='在当前帧登记所有控制骨的有效通道，含整体变换和两条滑块')
        btn(r,'复位开合','reset',icon='LOOP_BACK',tip='恢复自由闭合和展平，保留整副位置、尺寸和钥匙')
        if a.get('hc06_studio'):layout.label(text='摄影棚版带有示范动画',icon='INFO')
        elif a.animation_data and a.animation_data.action:layout.label(text='当前已有骨骼关键帧',icon='ACTION')

classes=(HC06_OT_control,HC06_PT_rig)
def register():
    for cls in classes:bpy.utils.register_class(cls)
    bpy.types.Object.hc06_uniform=FloatProperty(name='整体倍率',description='同步写入 Master 骨骼的三个缩放值。可用整副插帧记录',get=get_scale,set=change_size,min=.05,max=10.,soft_min=.5,soft_max=2.5,precision=3,step=1,options={'SKIP_SAVE'})
    bpy.types.PoseBone.hc06_slot=IntProperty(name='收紧档',description='-1 解锁，0 扣合，1 到 12 逐档收紧',get=get_slot,set=set_slot,min=-1,max=12,soft_min=0,soft_max=12,options={'SKIP_SAVE'})
def unregister():
    for k,n in [(bpy.types.Object,'hc06_uniform'),(bpy.types.PoseBone,'hc06_slot')]:
        if hasattr(k,n):delattr(k,n)
    for cls in reversed(classes):bpy.utils.unregister_class(cls)

def reveal():
    c=bpy.context
    if not c.screen:return None
    a=current(c)
    if not a:return None
    done=False
    for area in c.screen.areas:
        if area.type!='VIEW_3D':continue
        s=area.spaces.active;s.show_region_ui=True
        r=next((region for region in area.regions if region.type=='UI'),None)
        if not r:continue
        try:
            with c.temp_override(area=area,region=r):
                r.active_panel_category='骨骼控制'
                done=(r.active_panel_category=='骨骼控制')
        except (TypeError,RuntimeError,ValueError):pass
        area.tag_redraw()
    reveal.tries+=1
    return None if done or reveal.tries>=8 else .25
reveal.tries=0
if __name__=='__main__':
    if not hasattr(bpy.types,'HC06_PT_rig'):register()
    if not bpy.app.background:bpy.app.timers.register(reveal,first_interval=.35)

