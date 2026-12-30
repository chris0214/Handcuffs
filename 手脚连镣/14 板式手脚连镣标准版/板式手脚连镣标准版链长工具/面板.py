"""Optional Blender panel. The geometry nodes run without this add-on."""
import bpy, math
import numpy as np
from mathutils import Matrix,Vector
from .链条 import Net
from .款式 import DEFAULTS,names,desc,jaw,tooth,SLUGS

def make_data(net):
    mesh=bpy.data.meshes.new('链路 · '+SLUGS[net.h])
    mesh.from_pydata((net.P*.001).tolist(),[],[])
    for key,values in net.attributes().items():
        vector=values.ndim==2
        attr=mesh.attributes.new(key,'FLOAT_VECTOR' if vector else 'FLOAT','POINT')
        attr.data.foreach_set('vector' if vector else 'value',np.asarray(values,dtype='f',order='C').ravel())
    mesh.update()
    return mesh

def target(ctx):
    candidates=[o for o in ctx.view_layer.objects if o.type=='ARMATURE' and 'linked_set' in o]
    if ctx.object in candidates:return ctx.object
    if len(candidates)==1:return candidates[0]
def change(rig,net):
    h=net.h
    # The offset bones separate the new rest spacing from keyed poses.
    # Replacing the source point cloud also invalidates stale simulation data.
    line=next(o for o in rig.children if o.get('linkage'))
    old=line.data
    data=make_data(net)
    line.data=data
    if old.users==0:bpy.data.meshes.remove(old)
    b=rig.pose.bones
    for j,name in enumerate(names(h)):
        slot=b['Base_'+name]
        off=Vector(net.H[j]*.001)-Vector(rig['orig_'+name])
        slot.location=slot.bone.matrix_local.to_3x3().inverted()@off
    rig['actual']=net.sizes
    rig['config']=[rig['脚间长度'],rig['连接链长']]
    rig['link_count']=sum(len(e['kinds']) for e in net.spans)-(2 if h==3 else 0)
    scene=bpy.context.scene
    # Reframe only the supplied still camera and floor when present.
    camera=scene.camera
    if camera and camera.name=='产品相机' and camera.data.type=='ORTHO':
        target=np.array([0.,.175,(.56 if not h else .515)]) if h<2 else np.array([0.,0.,.178 if h==2 else .207])
        default=[1.135,1.135,.717,.854][h]
        ref=Net(h)
        if net.sizes==ref.sizes and np.max(abs(net.H-ref.H))<.01:
            size=default
        else:
            space=camera.rotation_euler.to_matrix()
            points=np.concatenate([net.P,net.H[:net.endpoints]+np.array([(-1 if j%2==0 else 1)*131 for j in range(net.endpoints)])[:,None]*np.array([1.,0.,0.])])*.001
            proj=points@np.asarray(space)
            target=np.asarray(space)@((proj.min(0)+proj.max(0))*.5)
            aspect=scene.render.resolution_x/scene.render.resolution_y
            size=max(np.ptp(proj[:,0])+.156,(np.ptp(proj[:,1])+.185)*aspect)
        camera.location=Vector(target)+camera.rotation_euler.to_matrix()@Vector((0,0,2.8 if h<2 else 1.64))
        camera.data.ortho_scale=size
        floor=scene.objects.get('反光底板')
        if floor and '已烘焙' not in scene:floor.location.z=min(.011,np.min(net.P[:,2])*.001-.085)
    rig.update_tag();line.update_tag()
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
class LINKED_OT_set(bpy.types.Operator):
    bl_idname='linkedirons.set'
    bl_label='联铐控制'
    bl_options={'REGISTER','UNDO'}
    cmd:bpy.props.StringProperty()
    def execute(self,context):
        rig=target(context)
        if not rig:return {'CANCELLED'}
        h=rig['linked_set'];b=rig.pose.bones;ns=names(h);cmd=self.cmd
        if context.object!=rig or rig.mode!='POSE':
            if context.mode not in ('OBJECT','POSE'):return {'CANCELLED'}
            if context.mode=='POSE':bpy.ops.object.mode_set(mode='OBJECT')
            bpy.ops.object.select_all(action='DESELECT')
            rig.select_set(True);context.view_layer.objects.active=rig
            bpy.ops.object.mode_set(mode='POSE')
        ctrls=['ROOT']+ns+[jaw(k) for k in ns]
        if cmd in ['length','keep','default','short','long','legacy']:
            if context.scene.get("已烘焙",False):
                self.report({'WARNING'},'请先在接触物理中清除烘焙');return {'CANCELLED'}
            if cmd=='default':rig['脚间长度'],rig['连接链长']=DEFAULTS[h]
            if cmd in ('short','long'):
                rig['脚间长度']=([405,280,333,413] if cmd=='short' else [750,636,735,821])[h]
                if h<2:rig['连接链长']=550 if cmd=='short' else 880
            if cmd=='legacy' and h>=2:rig['脚间长度']=163 if h==2 else 314
            net=Net(h,rig['脚间长度'],rig['连接链长'])
            if cmd=='keep' and h>=2:
                pins=[]
                for k in ns:
                    slot=b['Base_'+k]
                    pins.append(np.asarray(Vector(rig['orig_'+k])+slot.bone.matrix_local.to_3x3()@slot.location)*1000)
                distance=np.linalg.norm(pins[1]-pins[0])
                if distance>sum(net.spans[0]['lens'])-.1:
                    self.report({'WARNING'},'新链比初始间距短，请选「同步间距」或增加长度')
                    return {'CANCELLED'}
                net=Net(h,rig['脚间长度'],anchors=pins)
            change(rig,net)
            return {'FINISHED'}
        if cmd=='record':
            for n in ctrls:
                p=b[n]
                p.keyframe_insert('rotation_euler',group=n)
                if n in ns:
                    p.keyframe_insert('["锁定"]',group=n)
                if n in ns or n=='ROOT':p.keyframe_insert('location',group=n)
            b['ROOT'].keyframe_insert('scale',group='ROOT')
            b['ROOT'].keyframe_insert('["启用回摆"]',group='ROOT')
            return {'FINISHED'}
        if cmd in ('clear','demo'):
            current=rig.animation_data.action if rig.animation_data else None
            if cmd=='demo' and current and not current.get('linked_demo'):
                self.report({'WARNING'},'已有动作，请在新副本里试播')
                return {'CANCELLED'}
            if cmd=='demo' and current:rig.animation_data.action=None
            for k in ctrls:b[k].matrix_basis=Matrix.Identity(4)
            for k in ns:b[k]['锁定']=False
            b['ROOT']['启用回摆']=True
            if cmd=='demo':
                if not current:
                    act=next((a for a in bpy.data.actions if a.get('linked_demo')==SLUGS[h]),None)
                    if act is None:return {'CANCELLED'}
                    rig.animation_data_create().action=act
                context.scene.frame_set(1)
            cmd='ROOT'
        if ':' in cmd:
            act,k=cmd.split(':');p=b[k];arm=b[jaw(k)]
            p['锁定']=act=='lock'
            arm.rotation_euler.z=math.radians({'open':65.,'close':0.,'lock':0.,'tight':-5.}[act])
            cmd=arm.name
        for p in b:p.select=p.name==cmd
        rig.data.bones.active=b[cmd].bone
        rig.update_tag();context.view_layer.update()
        return {'FINISHED'}
class LINKED_PT_pose(bpy.types.Panel):
    bl_label='独立铐环与链条'
    bl_idname='LINKED_PT_pose'
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category='骨骼控制'
    @classmethod
    def poll(cls,context):return target(context) is not None
    def draw(self,context):
        r=target(context);h=r['linked_set'];b=r.pose.bones;ui=self.layout
        def bt(row,cmd,text):
            row.operator('linkedirons.set',text=text).cmd=cmd
        row=ui.row(align=True)
        bt(row,'ROOT','整体')
        for n in names(h):bt(row,n,desc(n))
        ui.prop(b['ROOT'],'["启用回摆"]',text='链条物理回摆')
        box=ui.box();box.label(text='链长 · 毫米')
        box.prop(r,'["脚间长度"]',text='脚间横链')
        if h<2:box.prop(r,'["连接链长"]',text='手脚中链')
        row=box.row(align=True)
        if h>=2:bt(row,'legacy','短链原长')
        for key,t in [('short','短'),('default','标准'),('long','长')]:bt(row,key,t)
        row=box.row()
        row.alert=list(r['config'])!=[r['脚间长度'],r['连接链长']]
        if h>=2:
            bt(row,'keep','保持铐位');bt(row,'length','同步间距')
            box.label(text='以上两种应用方式都会回第 1 帧')
        else:bt(row,'length','应用链长 · 回第 1 帧')
        box.label(text='实际 '+ ' / '.join(str(x) for x in r['actual'] if x)+' mm · '+str(r['link_count'])+' 节')
        for n in names(h):
            box=ui.box()
            row=box.row(align=True)
            bt(row,jaw(n),desc(n)+('齿弧' if tooth(h,n) else '圆弧'))
            row.prop(b[n],'["锁定"]',text='锁定')
            row=box.row();row.enabled=not b[n]['锁定']
            row.prop(b[jaw(n)],'rotation_euler',index=2,text='开合角')
            row=box.row(align=True)
            for k,t in [('open','打开'),('close','合拢'),('lock','闭锁')]:bt(row,k+':'+n,t)
            if tooth(h,n):bt(row,'tight:'+n,'收紧')
        row=ui.row(align=True)
        bt(row,'record','姿态插帧');bt(row,'clear','复位')
        demo=r.animation_data and r.animation_data.action and r.animation_data.action.get('linked_demo')
        bt(ui,'demo','卸下演示' if demo else '载入演示 · 空格播放')
        if demo:ui.label(text='编辑前先卸下演示',icon='INFO')
        ui.label(text='总控 S 等比缩放 · 改后顺播')
def register():
    for cls in (LINKED_OT_set,LINKED_PT_pose):
        if cls.is_registered:continue
        old=getattr(bpy.types,cls.__name__,None)
        if old:bpy.utils.unregister_class(old)
        bpy.utils.register_class(cls)
