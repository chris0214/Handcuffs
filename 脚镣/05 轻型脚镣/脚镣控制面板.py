"""Light Irons | Blender 5.3 pose controls. No preference edits or file I/O."""
bl_info = {
    "name":"轻型脚镣姿态控制", "author":"Light Irons",
    "version":(1,0,0),"blender":(5,3,0),"category":"Rigging",
    "location":"3D View > Sidebar > 骨骼控制",
    "description":"姿态骨选择、开合与整套道具插帧"
}
import bpy

def is_rig(o):
    if not o or o.type!='ARMATURE' or o.get("light_irons_pose")!=3:
        return False
    return all(key in o.pose.bones for key in ('ROOT','L_Cuff','R_Cuff','L_Jaw','R_Jaw','L_Twist','R_Twist'))

def focus(context,rig,key):
    if rig.mode!='POSE':
        bpy.ops.object.mode_set(mode='POSE')
    for pb in rig.pose.bones:
        pb.select=pb.name==key
    rig.data.bones.active=rig.data.bones[key]

def insert(rig):
    for pb in rig.pose.bones:
        if pb.name.startswith(('MCH','DEF')):continue
        if pb.name.endswith('_Jaw'):
            pb.keyframe_insert(data_path='rotation_euler',index=1,group=pb.name)
        elif pb.name.endswith('_Twist'):
            pb.keyframe_insert(data_path='rotation_euler',index=0,group=pb.name)
        else:
            for attr in (['location','rotation_euler','scale'] if pb.name=='ROOT' else ['location','rotation_euler']):
                pb.keyframe_insert(data_path=attr,group=pb.name)
        for prop in ('总倍率','启用回摆','黑色包胶','上锁','收紧档'):
            if prop in pb:pb.keyframe_insert(data_path='["'+prop+'"]',group=pb.name)

class LI53_OT_pose(bpy.types.Operator):
    bl_idname="light_irons.pose_control"
    bl_label="轻型脚镣 · 姿态操作"
    bl_options={'REGISTER','UNDO'}
    key:bpy.props.StringProperty(name="姿态骨")
    action:bpy.props.StringProperty(default="PICK",name="动作")
    @classmethod
    def poll(cls,context):
        return is_rig(context.object) and context.object.mode in {'POSE','OBJECT'}
    @classmethod
    def description(cls,context,props):
        return {'KEY':'为整套可见姿态骨与控制属性插入关键帧','OPEN':'解锁并打开齿环至 88°','CLOSE':'归零齿环角度并上锁，保留收紧档位','RESET':'恢复这一侧的姿态，不移除已有关键帧'}.get(props.action,'选中 '+props.key+'。把鼠标移到视图，用 G、R 或 S 操作')
    def execute(self,context):
        rig=context.object
        if self.action=='KEY':
            insert(rig)
            self.report({'INFO'},'姿态和控制属性已插帧')
            return {'FINISHED'}
        if self.key not in rig.pose.bones:return {'CANCELLED'}
        B=rig.pose.bones
        focus(context,rig,self.key)
        if self.action in {'OPEN','CLOSE','RESET'}:
            side=self.key[0]
            grip=B[side+'_Cuff'];jaw=B[side+'_Jaw']
            grip['上锁']=self.action=='CLOSE'
            jaw.rotation_euler[1]=1.53588974175501 if self.action=='OPEN' else 0.0
            if self.action=='RESET':
                grip.location=(0.,0.,0.);grip.rotation_euler=(0.,0.,0.)
                B[side+'_Twist'].rotation_euler=(0.,0.,0.)
                grip['收紧档']=0
            rig.update_tag()
        return {'FINISHED'}

def button(row,key,text,action='PICK',on=False):
    op=row.operator('light_irons.pose_control',text=text,depress=on)
    op.key=key;op.action=action

class LI53_PT_panel(bpy.types.Panel):
    bl_idname="LI53_PT_irons"
    bl_label="轻型脚镣"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="骨骼控制"
    bl_order=0
    @classmethod
    def poll(cls,context):return is_rig(context.object)
    def draw(self,context):
        col=self.layout;rig=context.object
        if rig.mode=='OBJECT':
            button(col,'L_Cuff','进入姿态模式')
            return
        if rig.mode!='POSE':
            col.label(text='请切换到姿态模式')
            return
        B=rig.pose.bones;root=B['ROOT']
        active=rig.data.bones.active.name if rig.data.bones.active else ''
        row=col.row(align=True)
        for key,text in [('L_Cuff','左铐'),('ROOT','总控'),('R_Cuff','右铐')]:
            button(row,key,text,on=active==key)
        col.label(text='G 移动     R 旋转     S 缩放总控')
        box=col.box()
        box.prop(root,'["总倍率"]',text='总倍率')
        row=box.row(align=True)
        row.prop(root,'["启用回摆"]',text='物理回摆',toggle=True)
        if '黑色包胶' in root:row.prop(root,'["黑色包胶"]',text='黑色包胶',toggle=True)
        for side,title in (('L','左铐'),('R','右铐')):
            grip=B[side+'_Cuff'];jaw=B[side+'_Jaw'];swivel=B[side+'_Twist']
            box=col.box();row=box.row(align=True)
            for pb,txt in [(grip,title),(jaw,'齿环'),(swivel,'转头')]:
                button(row,pb.name,txt,on=active==pb.name)
            row=box.row(align=True)
            button(row,jaw.name,'打开','OPEN')
            button(row,grip.name,'闭锁','CLOSE')
            button(row,grip.name,'归位','RESET')
            row=box.row(align=True)
            row.prop(grip,'["上锁"]',text='锁定',toggle=True)
            value=row.row(align=True);value.enabled=bool(grip['上锁'])
            value.prop(grip,'["收紧档"]',text='收紧档')
            row=box.row(align=True);row.enabled=not grip['上锁']
            row.prop(jaw,'rotation_euler',index=1,text='开合')
            box.prop(swivel,'rotation_euler',index=0,text='转头')
        row=col.row();row.scale_y=1.2
        button(row,'ROOT','整套姿态插帧','KEY')
        col.label(text='从首帧播放可重算回摆',icon='INFO')

classes=(LI53_OT_pose,LI53_PT_panel)

def show_panel():
    # A launch helper for this session, only in an already open Light Irons file.
    for win in bpy.context.window_manager.windows:
        o=win.view_layer.objects.active
        if not is_rig(o):continue
        for area in win.screen.areas:
            if area.type!='VIEW_3D':continue
            sp=area.spaces.active
            sp.show_region_ui=True
            region=next((r for r in area.regions if r.type=='UI'),None)
            if region:
                with bpy.context.temp_override(window=win,area=area,region=region):
                    if o.mode=='OBJECT':focus(bpy.context,o,'L_Cuff')
                    try:region.active_panel_category='骨骼控制'
                    except (RuntimeError,AttributeError,TypeError):pass
                area.tag_redraw()
    return None

def register():
    for cls in classes:bpy.utils.register_class(cls)
    if not bpy.app.background:bpy.app.timers.register(show_panel,first_interval=.6)
def unregister():
    if bpy.app.timers.is_registered(show_panel):bpy.app.timers.unregister(show_panel)
    for cls in reversed(classes):bpy.utils.unregister_class(cls)

if __name__=='__main__':
    if not hasattr(bpy.types,'LI53_PT_irons'):register()
    elif not bpy.app.background:show_panel()

