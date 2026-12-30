"""Only registers a Blender UI for the current process. No global preferences."""
import bpy
from math import radians
from mathutils import Matrix

def target(context):
    rig=context.object
    if rig and rig.type=='ARMATURE' and rig.get('round_irons'):
        return rig
    return next((r for r in context.view_layer.objects if r.type=='ARMATURE' and r.get('round_irons')),None)

class ROUND_OT_pose(bpy.types.Operator):
    bl_idname="roundirons.pose"
    bl_label="圆环姿态"
    bl_options={'REGISTER','UNDO'}
    action:bpy.props.StringProperty()
    def execute(self,context):
        rig=target(context);b=rig.pose.bones
        if context.object!=rig or rig.mode!='POSE':
            if context.mode not in ('OBJECT','POSE'):
                self.report({'WARNING'},'请先回到物体或姿态模式')
                return {'CANCELLED'}
            if context.mode=='POSE':bpy.ops.object.mode_set(mode='OBJECT')
            bpy.ops.object.select_all(action='DESELECT')
            rig.select_set(True);context.view_layer.objects.active=rig
            bpy.ops.object.mode_set(mode='POSE')
        cmd=self.action
        if cmd=='record':
            for n in ('ROOT','L_Cuff','R_Cuff','L_Jaw','R_Jaw'):
                bone=b[n]
                for ch in ('location','rotation_euler','scale'):
                    if ch=='scale' and n!='ROOT':continue
                    if ch=='location' and 'Jaw' in n:continue
                    bone.keyframe_insert(ch,group=n)
                if n.endswith('Cuff'):bone.keyframe_insert('["锁定"]',group=n)
            b['ROOT'].keyframe_insert('["启用回摆"]',group='ROOT')
            return {'FINISHED'}
        if cmd=='clear':
            for bone in b:bone.matrix_basis=Matrix.Identity(4)
            for s in 'LR':b[s+'_Cuff']['锁定']=False
            b['ROOT']['启用回摆']=True
            rig.update_tag()
            cmd='ROOT'
        if cmd=='demo':
            if rig.animation_data and rig.animation_data.action and rig.animation_data.action.get('round_demo'):
                rig.animation_data.action=None
                for bone in b:bone.matrix_basis=Matrix.Identity(4)
                rig.update_tag()
            elif rig.animation_data and rig.animation_data.action:
                self.report({'WARNING'},'已有动作，请在新副本里试播')
                return {'CANCELLED'}
            else:
                demo=next((a for a in bpy.data.actions if a.get('round_demo')==rig['round_irons']),None)
                if not demo:return {'CANCELLED'}
                rig.animation_data_create().action=demo
                for s in 'LR':b[s+'_Cuff']['锁定']=False
                b['ROOT']['启用回摆']=True
            context.scene.frame_set(1)
            return {'FINISHED'}
        if cmd.startswith(('open','close','lock')):
            s=cmd[-1];grip=b[s+'_Cuff'];jaw=b[s+'_Jaw']
            grip['锁定']=cmd.startswith('lock')
            jaw.rotation_euler.z=radians(77) if cmd.startswith('open') else 0
            rig.update_tag()
            cmd=jaw.name
        for bone in b:bone.select=bone.name==cmd
        rig.data.bones.active=rig.data.bones[cmd]
        context.view_layer.update()
        return {'FINISHED'}

class ROUND_PT_control(bpy.types.Panel):
    bl_idname="ROUND_PT_control"
    bl_label="圆环脚镣"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="骨骼控制"
    @classmethod
    def poll(cls,context):return target(context) is not None
    def draw(self,context):
        rig=target(context);b=rig.pose.bones;ui=self.layout
        def button(row,name,text):
            row.operator('roundirons.pose',text=text).action=name
        row=ui.row(align=True)
        for name,text in [('L_Cuff','左环'),('ROOT','整体'),('R_Cuff','右环')]:button(row,name,text)
        ui.prop(b['ROOT'],'["启用回摆"]',text='链条回摆')
        for s,cn in zip('LR','左右'):
            grip=b[s+'_Cuff'];jaw=b[s+'_Jaw']
            box=ui.box();row=box.row(align=True)
            button(row,jaw.name,cn+'活动弧')
            row.prop(grip,'["锁定"]',text='锁定')
            row=box.row();row.enabled=not grip['锁定']
            row.prop(jaw,'rotation_euler',index=2,text='开合角')
            row=box.row(align=True)
            for cmd,title in [('open','打开'),('close','合拢'),('lock','闭锁')]:button(row,cmd+s,title)
        row=ui.row(align=True)
        button(row,'record','姿态插帧');button(row,'clear','复位')
        demo=rig.animation_data and rig.animation_data.action and rig.animation_data.action.get('round_demo')
        button(ui,'demo','卸下演示' if demo else '载入演示 · 按空格播放')
        if demo:ui.label(text='编辑前请先卸下演示',icon='INFO')
        ui.label(text='总控按 S 等比缩放')
        ui.label(text='改过动作后回第 1 帧顺播')

def register():
    for cls in (ROUND_OT_pose,ROUND_PT_control):
        old=getattr(bpy.types,cls.__name__,None)
        if old:bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
if __name__=='__main__':register()
