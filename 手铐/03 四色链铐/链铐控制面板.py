"""链铐 Rig53 | Blender 5.3. Embedded panel. Can also be run from the Text Editor."""
import bpy
from math import radians
from bpy.props import StringProperty, EnumProperty

bl_info = dict(name='四色链铐姿态控制', author='Chain Rig', version=(1, 0, 0),
               blender=(5, 3, 0), location='3D View > Sidebar > 骨骼控制', category='Rigging')

def enabled(context):
    ob=context.active_object
    return bool(ob and ob.type=='ARMATURE' and ob.data.get('ChainPose53')==1)

def selecting(context, name):
    ob=context.active_object
    p=ob.pose.bones
    for b in p:b.select=False
    b=p[name]
    b.hide=False
    for group in b.bone.collections:group.is_visible=True
    b.select=True
    ob.data.bones.active=b.bone

def channels(bones):
    base=bones['总控']
    yield base,'location',-1
    yield base,'rotation_euler',-1
    yield base,'scale',-1
    for attr in ['整体倍率','配色','移动演示','开合演示']:
        yield base,'["'+attr+'"]',-1
    for side in 'LR':
        hand=bones['铐体.'+side]
        for attr in ['location','rotation_euler','["上锁"]','["收紧档"]']:
            yield hand,attr,-1
        yield bones['开合.'+side],'rotation_euler',2
        yield bones['翻转.'+side],'rotation_euler',0

def key_pose(ob,items):
    for pb,attr,idx in items:
        pb.keyframe_insert(data_path=attr,index=idx,group=pb.name)

class CHAIN53_OT_choose(bpy.types.Operator):
    bl_idname='chain53.choose'
    bl_label='选中控制骨'
    bl_description='选中这根姿态骨，在视图里按 G 移动或按 R 旋转'
    bl_options={'UNDO','INTERNAL'}
    bone_name: StringProperty()
    @classmethod
    def poll(cls,context):
        return enabled(context) and context.mode in {'OBJECT','POSE'}
    def execute(self,context):
        if context.mode=='OBJECT':
            context.active_object.select_set(True)
            bpy.ops.object.mode_set(mode='POSE')
        selecting(context,self.bone_name)
        return {'FINISHED'}

class CHAIN53_OT_pose(bpy.types.Operator):
    bl_idname='chain53.pose'
    bl_label='链铐姿态'
    bl_description='应用姿势。打开自动插帧时也会记录对应的控制骨'
    bl_options={'UNDO','INTERNAL'}
    side: StringProperty(default='L')
    action: EnumProperty(items=[
        ('CLOSE','合拢','合拢并保持可旋转'),('OPEN','张开','解锁并转到 75°'),
        ('LOCK','锁上','合拢上锁，保留收紧档'),('RESET','复位','还原两铐和总控，保留配色和已有关键帧'),
        ('KEY','记录整套','给 7 根控制骨的有效通道及开关插入关键帧')])
    @classmethod
    def poll(cls,context):
        return enabled(context) and context.mode=='POSE'
    def execute(self,context):
        ob=context.active_object
        p=ob.pose.bones
        root=p['总控']
        if self.action=='KEY':
            key_pose(ob,channels(p))
            self.report({'INFO'},'已记录当前帧的 7 根控制骨及开关')
            return {'FINISHED'}
        if self.action=='RESET':
            for name in ('总控','铐体.L','铐体.R','开合.L','开合.R','翻转.L','翻转.R'):
                p[name].location=(0,0,0)
                p[name].rotation_euler=(0,0,0)
                p[name].scale=(1,1,1)
            root['整体倍率']=1.
            root['开合演示']=root['移动演示']=False
            for side in 'LR':
                p['铐体.'+side]['上锁']=False
                p['铐体.'+side]['收紧档']=0
            selecting(context,'总控')
            changed=channels(p)
        else:
            hand=p['铐体.'+self.side]
            bow=p['开合.'+self.side]
            root['开合演示']=False
            hand['上锁']=self.action=='LOCK'
            bow.rotation_euler.z=radians(75) if self.action=='OPEN' else 0.
            selecting(context,bow.name if self.action!='LOCK' else hand.name)
            changed=[(root,'["开合演示"]',-1),(hand,'["上锁"]',-1),(bow,'rotation_euler',2)]
        ob.update_tag()
        if context.scene.tool_settings.use_keyframe_insert_auto:
            key_pose(ob,changed)
        context.view_layer.update()
        return {'FINISHED'}

def choose(layout,name,text,active):
    layout.operator('chain53.choose',text=text,depress=(name==active)).bone_name=name

def action(layout,what,text,side='L'):
    btn=layout.operator('chain53.pose',text=text)
    btn.side=side
    btn.action=what

class VIEW3D_PT_chain_pose53(bpy.types.Panel):
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='骨骼控制'
    bl_label='链铐  |  姿态控制'
    bl_idname='VIEW3D_PT_chain_pose53'
    @classmethod
    def poll(cls,context):
        return enabled(context) and context.mode in {'POSE','OBJECT'}
    def draw(self,context):
        lo=self.layout
        if context.mode=='OBJECT':
            choose(lo,'总控','进入姿态模式','')
            return
        p=context.active_object.pose.bones
        root=p['总控']
        active=context.active_pose_bone.name if context.active_pose_bone else ''
        row=lo.row(align=True)
        choose(row,'总控','总控',active)
        choose(row,'铐体.L','左铐',active)
        choose(row,'铐体.R','右铐',active)
        lo.label(text='G 移动   R 旋转   S 整套缩放')
        lo.prop(root,'["整体倍率"]',text='整体倍率',slider=True)
        row=lo.row(align=True)
        row.prop(root,'["配色"]',text='配色')
        row.label(text=('玫瑰金','粉色','黑色','红色')[min(3,max(0,int(root['配色'])))])
        if root['开合演示'] or root['移动演示']:
            row=lo.row()
            row.alert=True
            row.label(text='演示中，手动摆姿请先关演示')
        for side,txt in [('L','左'),('R','右')]:
            box=lo.box()
            hand=p['铐体.'+side]
            row=box.row(align=True)
            choose(row,hand.name,txt+'铐 · '+side,active)
            row.prop(hand,'["上锁"]',text='上锁',toggle=True)
            row=box.row(align=True)
            choose(row,'开合.'+side,'开合',active)
            if hand['上锁']:
                row.prop(hand,'["收紧档"]',text='收紧',slider=True)
            else:
                row.prop(p['开合.'+side],'rotation_euler',index=2,text='角度')
            row=box.row(align=True)
            choose(row,'翻转.'+side,'翻转',active)
            row.prop(p['翻转.'+side],'rotation_euler',index=0,text='角度')
            row=box.row(align=True)
            for what,text in [('OPEN','张开'),('CLOSE','合拢'),('LOCK','锁上')]:
                action(row,what,text,side)
        row=lo.row(align=True)
        action(row,'KEY','整套插帧')
        action(row,'RESET','复位')
        row=lo.row(align=True)
        row.prop(root,'["移动演示"]',text='移动演示',toggle=True)
        row.prop(root,'["开合演示"]',text='开合演示',toggle=True)
        lo.label(text='链条自动跟随 · 从第 1 帧播放')

classes=(CHAIN53_OT_choose,CHAIN53_OT_pose,VIEW3D_PT_chain_pose53)
def reveal_tab():
    # Category tabs are built by the first UI draw. Only touch the active
    # file's rig view, once, never the user's preferences or other layouts.
    if bpy.app.background:return
    if not getattr(bpy.types,'VIEW3D_PT_chain_pose53',None):return
    reveal_tab.tries+=1
    screen=getattr(bpy.context,'screen',None)
    if screen and enabled(bpy.context):
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            if not space.show_region_ui:
                space.show_region_ui=True
                continue
            region=next((r for r in area.regions if r.type=='UI' and r.width>1),None)
            if not region:continue
            try:
                if region.active_panel_category not in ('',None,'UNSUPPORTED'):
                    region.active_panel_category='骨骼控制'
                    area.tag_redraw()
                    if region.active_panel_category=='骨骼控制':return
            except (AttributeError,TypeError,RuntimeError,ValueError):
                pass
    if reveal_tab.tries<12:return .12
reveal_tab.tries=0
def unregister():
    if bpy.app.timers.is_registered(reveal_tab):bpy.app.timers.unregister(reveal_tab)
    for cls in reversed(classes):
        old=getattr(bpy.types,cls.__name__,None)
        if old is not None:bpy.utils.unregister_class(old)
def register():
    unregister()
    for cls in classes:bpy.utils.register_class(cls)
    if not bpy.app.background:
        reveal_tab.tries=0
        bpy.app.timers.register(reveal_tab,first_interval=.18)
if __name__ in {'__main__','chain_rig_ui','链铐控制面板'} or __name__.startswith('chain_rig_ui.'):
    register()

