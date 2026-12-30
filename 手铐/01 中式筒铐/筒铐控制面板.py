bl_info={"name":"筒铐姿态控制","author":"TongKao","version":(5,9,0),"blender":(4,5,0),"category":"Rigging","location":"3D View > N > 骨骼控制"}
import bpy
from math import radians
from bpy.props import StringProperty
CTRL=('整体','手腕.L','手腕.R','开合.L','开合.R')

def rig(ctx):
    ob=ctx.object
    if ob and ob.type=='ARMATURE' and ob.get('tk_rig_version')=='5.9':return ob
    return next((o for o in ctx.scene.objects if o.type=='ARMATURE' and o.get('tk_rig_version')=='5.9'),None)

def focus(ctx,ob,key):
    if ctx.object!=ob or ob.mode!='POSE':
        if ctx.object and ctx.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        ob.hide_set(False);ob.select_set(True);ctx.view_layer.objects.active=ob
        bpy.ops.object.mode_set(mode='POSE')
    for k in CTRL:
        ob.data.bones[k].select=k==key
    ob.data.bones.active=ob.data.bones[key]

class TK59_OT_cmd(bpy.types.Operator):
    bl_idname='tk59.control'
    bl_label='筒铐姿态'
    bl_options={'REGISTER','UNDO'}
    cmd:StringProperty()
    bone:StringProperty(default='整体')
    @classmethod
    def poll(cls,ctx):return rig(ctx)!=None and ctx.mode in ('OBJECT','POSE')
    def execute(self,ctx):
        arm=rig(ctx);p=arm.pose.bones
        if self.cmd=='PICK':
            focus(ctx,arm,self.bone)
        if self.cmd in {'OPEN','CLOSE','LOCK'}:
            c=self.bone[-1]
            hand=p['手腕.'+c]
            hand['上锁']=self.cmd=='LOCK'
            p['开合.'+c].rotation_euler[1]=radians(76 if self.cmd=='OPEN' else 0)
            focus(ctx,arm,'开合.'+c)
        if self.cmd=='RESET':
            for k in CTRL:
                b=p[k];b.location=(0,0,0);b.rotation_euler=(0,0,0);b.scale=(1,1,1)
                if k.startswith('手腕.'):
                    b['上锁']=False;b['翻转角']=0.
            focus(ctx,arm,'整体')
        if self.cmd=='KEY':
            f=ctx.scene.frame_current
            for k in CTRL:
                paths=['rotation_euler']
                if not k.startswith('开合.'):paths+=['location']
                if k=='整体':paths+=['scale','["链条摆动"]']
                if k.startswith('手腕.'):paths+=['["上锁"]','["翻转角"]']
                for path in paths:p[k].keyframe_insert(data_path=path,frame=f,group=k)
            self.report({'INFO'},'已为 5 根控制骨插入关键帧')
        if self.cmd=='START':ctx.scene.frame_set(ctx.scene.frame_start)
        arm.update_tag()
        ctx.view_layer.update()
        return {'FINISHED'}

def button(row,txt,op,bone='整体',icon='NONE',on=False):
    x=row.operator('tk59.control',text=txt,icon=icon,depress=on)
    x.cmd=op;x.bone=bone

class TK59_PT_main(bpy.types.Panel):
    bl_idname='TK59_PT_main'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='骨骼控制'
    bl_label='筒铐  |  姿态控制'
    @classmethod
    def poll(cls,ctx):return rig(ctx)!=None
    def draw(self,ctx):
        arm=rig(ctx);p=arm.pose.bones
        layout=self.layout
        layout.use_property_decorate=False
        a=arm.data.bones.active
        current=a.name if a and ctx.mode=='POSE' else ''
        box=layout.column(align=True)
        box.scale_y=1.24
        button(box,'整体   ·   '+arm['初始姿势'],'PICK',icon='ARMATURE_DATA',on=current=='整体')
        row=box.row(align=True)
        for side,c in [('左腕','L'),('右腕','R')]:
            button(row,side,'PICK','手腕.'+c,on=current=='手腕.'+c)
        layout.label(text='G 移动   R 旋转   S 整体缩放')
        for c,jp in [('L','左'),('R','右')]:
            k='开合.'+c
            box=layout.box()
            row=box.row(align=True)
            button(row,jp+'侧开合','PICK',k,'BONE_DATA',current==k)
            hand=p['手腕.'+c]
            locked=bool(hand['上锁'])
            row.prop(hand,'["上锁"]',text='上锁',icon='LOCKED' if locked else 'UNLOCKED',toggle=True)
            row=box.row(align=True);row.active=not locked
            row.prop(p[k],'rotation_euler',index=1,text='开合')
            row=box.row(align=True)
            button(row,'打开','OPEN',k)
            button(row,'闭合','CLOSE',k)
            button(row,'锁上','LOCK',k)
            box.prop(hand,'["翻转角"]',text='翻转 °',slider=True)
        layout.prop(p['整体'],'["链条摆动"]',text='链条摆动',slider=True)
        row=layout.row(align=True)
        button(row,'回起帧','START',icon='REW')
        button(row,'复位','RESET',icon='LOOP_BACK')
        row=layout.row()
        row.scale_y=1.18
        button(row,'五骨打帧','KEY',icon='KEY_HLT')
        layout.label(text='第 1 帧摆位，播放看物理')

def show_panel():
    for win in bpy.context.window_manager.windows:
        if not any(ob.get('tk_rig_version')=='5.9' for ob in win.scene.objects):continue
        for area in win.screen.areas:
            if area.type!='VIEW_3D':continue
            area.spaces.active.show_region_ui=True
            region=next((r for r in area.regions if r.type=='UI'),None)
            if region:
                try:
                    with bpy.context.temp_override(window=win,area=area,region=region):
                        region.active_panel_category='骨骼控制'
                except (RuntimeError,TypeError,AttributeError) as err:
                    print('N > 骨骼控制',err)
            area.tag_redraw()
    return None

classes=(TK59_OT_cmd,TK59_PT_main)
def register():
    for cls in classes:
        old=getattr(bpy.types,cls.__name__,None)
        if old and old.__module__==__name__:bpy.utils.unregister_class(old)
        if not hasattr(bpy.types,cls.__name__):bpy.utils.register_class(cls)
    if not bpy.app.background:
        bpy.app.timers.register(show_panel,first_interval=.8)
def unregister():
    for cls in reversed(classes):bpy.utils.unregister_class(cls)
if __name__=='__main__':register()

