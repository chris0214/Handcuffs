"""JP240 物理版 V2，克里斯提亚娜。直接在 Blender 5.3 文本编辑器运行。"""

import bpy
from bpy.props import EnumProperty, PointerProperty, StringProperty, BoolProperty
from bpy.types import Menu, Operator, Panel, PropertyGroup

RIG = "JP240_CTRL"
BIND = "JP240 · 人物跟随"
PROPS = ("模式", "开合角度", "锁定", "收紧档", "翻转角")
PHYSICS = ("JP_Rigid.L", "JP_Rigid.R", "链条模拟 1", "链条模拟 2", "链条模拟 3")
SIDES = (("L", "左铐", ""), ("R", "右铐", ""))
MODES = (
    ("手动控制", "POSE_HLT", "用腕圈控制骨移动和旋转铐体"),
    ("手持跟随", "VIEW_PAN", "跟随手持目标，可绑定到持有者的手骨"),
    ("手腕跟随", "BONE_DATA", "跟随佩戴目标，可绑定到小臂末端的骨骼"),
    ("自由物理", "PHYSICS", "释放铐体，回到模拟起始帧连续播放"),
)


def wrist(context, side):
    return context.scene.objects[RIG].pose.bones["Wrist." + side]


def anchor(context, side, mode):
    name = {1: "JP_Hand.", 2: "JP_Wrist."}[mode] + side
    return context.scene.objects.get(name)


def refresh(context):
    context.scene.objects[RIG].update_tag()
    context.view_layer.update()
    for area in context.screen.areas if context.screen else ():
        if area.type == 'VIEW_3D':
            area.tag_redraw()


def baked(scene):
    return bool(scene.rigidbody_world and scene.rigidbody_world.point_cache.is_baked)


def sync_start(context, prime=False):
    """Copy the driven first-frame transforms into Bullet's initial object channels."""
    scene = context.scene
    if scene.frame_current != 1 or scene.frame_subframe or baked(scene):
        return
    scene.objects[RIG].update_tag()
    context.view_layer.update()
    # A moved prop can still have old, unconstrained object channels at frame one.
    # Sample all pivots first, then update both halves of each support in one pass.
    bases = {name: scene.objects[name].matrix_world.copy() for name in PHYSICS if name in scene.objects}
    for side in "LR":
        target = scene.objects.get("JP_MassTarget." + side)
        if target:
            for stem in ("JP_Support.", "JP_Compliance."):
                if stem + side in scene.objects:
                    bases[stem + side] = target.matrix_world.copy()
    for name, mat in bases.items():
        scene.objects[name].matrix_world = mat
    context.view_layer.update()
    # Warm up the world only on explicit reset / preset / bake, never on live edits.
    if prime and scene.frame_end >= 2 and scene.rigidbody_world and scene.rigidbody_world.enabled:
        try:
            scene.frame_set(2)
        finally:
            scene.frame_set(1)
        sync_start(context)


def step_channels(w):
    # Only discrete properties of this wrist, in the rig's own action slot.
    anim = w.id_data.animation_data
    if not anim or not anim.action or not anim.action_slot:
        return
    paths = {f'{w.path_from_id()}["{key}"]' for key in ("模式", "收紧档", "锁定")}
    for layer in anim.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(anim.action_slot)
            if bag:
                for curve in bag.fcurves:
                    if curve.data_path in paths:
                        for key in curve.keyframe_points:
                            key.interpolation = 'CONSTANT'
                        curve.update()


def record_transform(owner, location=True):
    if location:
        owner.keyframe_insert(data_path="location")
    rotation = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}
    owner.keyframe_insert(data_path=rotation.get(owner.rotation_mode, "rotation_euler"))


def record(context, side):
    w = wrist(context, side)
    for key in PROPS:
        w.keyframe_insert(data_path=f'["{key}"]')
    step_channels(w)
    record_transform(w)
    record_transform(w.id_data.pose.bones["Bow." + side], location=False)
    for mode in (1, 2):
        obj = anchor(context, side, mode)
        if obj:
            record_transform(obj)


def follows_rig(root):
    """Reject direct or indirect links back to JP240, including common rig drivers."""
    stack, seen = [root], set()
    while stack:
        obj = stack.pop()
        if not obj or obj in seen:
            continue
        if obj.name == RIG or obj.name.startswith("JP_"):
            return True
        seen.add(obj)
        stack.append(obj.parent)
        owners = [obj]
        if obj.type == 'ARMATURE':
            owners.extend(obj.pose.bones)
        for owner in owners:
            for c in owner.constraints:
                stack.append(getattr(c, "target", None))
                stack.extend(t.target for t in getattr(c, "targets", ()))
        if obj.animation_data:
            for curve in obj.animation_data.drivers:
                for var in curve.driver.variables:
                    stack.extend(t.id for t in var.targets if isinstance(t.id, bpy.types.Object))
    return False


def place(context, obj, world):
    """Apply a world-space match to the local channels under an existing Child Of."""
    con = obj.constraints.get(BIND)
    if con and not con.mute:
        before = obj.matrix_world.copy()
        con.mute = True
        try:
            context.view_layer.update()
            world = obj.matrix_world @ before.inverted_safe() @ world
            obj.matrix_world = world
            context.view_layer.update()
        finally:
            con.mute = False
    else:
        obj.matrix_world = world
    context.view_layer.update()


class JP240_PG_bind(PropertyGroup):
    side: EnumProperty(items=SIDES, name="铐体")
    role: EnumProperty(items=(('1', "手持", ""), ('2', "腕部", "")), name="跟随点")
    target: PointerProperty(type=bpy.types.Object, name="人物目标")
    bone: StringProperty(name="跟随骨骼")


class JP240_OT_select(Operator):
    bl_idname = "jp240.select"
    bl_label = "选择控制骨"
    bl_description = "进入姿态模式，选中这根控制骨"
    bl_options = {'UNDO'}
    bone: StringProperty()

    def execute(self, context):
        obj = context.view_layer.objects.get(RIG)
        if not obj or not obj.visible_get() or context.mode not in {'OBJECT', 'POSE'}:
            self.report({'ERROR'}, "请显示 JP240_CTRL，并切到物体或姿态模式")
            return {'CANCELLED'}
        if context.object != obj or context.mode != 'POSE':
            if context.mode == 'POSE':
                bpy.ops.object.mode_set(mode='OBJECT')
            bpy.ops.object.select_all(action='DESELECT')
            context.view_layer.objects.active = obj
            obj.select_set(True)
            bpy.ops.object.mode_set(mode='POSE')
        for bone in obj.pose.bones:
            bone.select = bone.name == self.bone
        obj.data.bones.active = obj.data.bones[self.bone]
        context.window_manager.jp240_bind.side = self.bone[-1]
        return {'FINISHED'}


class JP240_OT_switch(Operator):
    bl_idname = "jp240.switch"
    bl_label = "切换铐体模式"
    bl_description = "下拉菜单直接切换。贴合按钮先把控制目标移到当前铐位，再切换。开自动插帧时会记录这一侧"
    bl_options = {'UNDO'}
    side: EnumProperty(items=SIDES)
    mode: EnumProperty(items=tuple((str(i), label, tip) for i, (label, icon, tip) in enumerate(MODES)))
    match: BoolProperty(default=False)

    def execute(self, context):
        mode, side = int(self.mode), self.side
        w = wrist(context, side)
        if mode in (1, 2) and not anchor(context, side, mode):
            self.report({'ERROR'}, "找不到跟随点，请确认已载入完整场景")
            return {'CANCELLED'}
        if self.match and mode != 3:
            refresh(context)
            final = context.scene.objects.get("JP_Final." + side)
            if not final:
                self.report({'ERROR'}, "缺少铐体位置参照 JP_Final." + side)
                return {'CANCELLED'}
            world = final.evaluated_get(context.evaluated_depsgraph_get()).matrix_world.copy()
            if mode == 0:
                # Disable hand / wrist copy constraints before computing the bone's local pose.
                w["模式"] = 0
                refresh(context)
                w.matrix = w.id_data.matrix_world.inverted_safe() @ world
            else:
                place(context, anchor(context, side, mode), world)
        w["模式"] = mode
        refresh(context)
        if context.tool_settings.use_keyframe_insert_auto:
            record(context, side)
        sync_start(context)
        return {'FINISHED'}


class JP240_OT_key(Operator):
    bl_idname = "jp240.key"
    bl_label = "插入关键帧"
    bl_description = "记录当前帧的铐体位置和旋转、活动弓转角、腕圈属性及两种跟随点的位置和旋转"
    bl_options = {'UNDO'}
    side: EnumProperty(items=SIDES + (('BOTH', "双侧", ""),))

    def execute(self, context):
        for side in ("LR" if self.side == 'BOTH' else self.side):
            record(context, side)
        sync_start(context)
        self.report({'INFO'}, f"已记录第 {context.scene.frame_current} 帧")
        return {'FINISHED'}


class JP240_OT_calibrate(Operator):
    bl_idname = "jp240.calibrate"
    bl_label = "回首帧校准物理"
    bl_description = "跳到第 1 帧，把刚体起始位置对齐到当前动作。大幅调整摆位后先校准，再顺播"
    bl_options = {'UNDO'}

    def execute(self, context):
        scene = context.scene
        if baked(scene):
            self.report({'WARNING'}, "物理已烘焙，请用 01 动画控制版校准")
            return {'CANCELLED'}
        if not scene.rigidbody_world or any(name not in scene.objects for name in PHYSICS):
            self.report({'WARNING'}, "缺少刚体世界或模拟物体，请载入完整场景")
            return {'CANCELLED'}
        scene.frame_set(1)
        sync_start(context, prime=True)
        self.report({'INFO'}, "已校准第 1 帧，请从这里顺播")
        return {'FINISHED'}


class JP240_OT_bind(Operator):
    bl_idname = "jp240.bind"
    bl_label = "绑定人物"
    bl_description = "保持跟随点当前姿态，只跟随目标的位置和旋转。绑定或解除会影响整段动画"
    bl_options = {'UNDO'}
    remove: BoolProperty(default=False)

    def execute(self, context):
        if baked(context.scene):
            self.report({'WARNING'}, "物理已烘焙，请用 01 动画控制版绑定人物")
            return {'CANCELLED'}
        state = context.window_manager.jp240_bind
        obj = anchor(context, state.side, int(state.role))
        if not obj:
            self.report({'ERROR'}, "缺少跟随点，请载入完整场景")
            return {'CANCELLED'}
        con = obj.constraints.get(BIND)
        context.view_layer.update()
        before = obj.matrix_world.copy()
        if self.remove:
            if not con:
                return {'CANCELLED'}
            obj.constraints.remove(con)
            obj.matrix_world = before
        else:
            target = state.target
            if con:
                self.report({'ERROR'}, "该跟随点已有绑定，请先解除")
                return {'CANCELLED'}
            if not target or target.name not in context.view_layer.objects:
                self.report({'ERROR'}, "请指定当前视图层中的人物骨架或物体")
                return {'CANCELLED'}
            if follows_rig(target):
                self.report({'ERROR'}, "请指定独立于 JP240 的人物目标，避免循环依赖")
                return {'CANCELLED'}
            bone = state.bone if target.type == 'ARMATURE' else ""
            if bone and bone not in target.pose.bones:
                self.report({'ERROR'}, "所选骨骼不属于这个骨架，请重新选择")
                return {'CANCELLED'}
            con = obj.constraints.new('CHILD_OF')
            con.name, con.target, con.subtarget = BIND, target, bone
            con.use_scale_x = con.use_scale_y = con.use_scale_z = False
            con.set_inverse_pending = True
            context.view_layer.update()
            # Avoid leaving an invalid constraint or a visible jump in the shot.
            if not con.is_valid or max(abs(x-y) for a,b in zip(before, obj.matrix_world)
                                       for x,y in zip(a,b)) > 0.00005:
                obj.constraints.remove(con)
                refresh(context)
                self.report({'ERROR'}, "无法保持当前姿态，已撤销本次绑定。请检查目标的缩放和约束")
                return {'CANCELLED'}
        refresh(context)
        sync_start(context)
        self.report({'INFO'}, "已解除绑定" if self.remove else "已绑定，位置已保留")
        return {'FINISHED'}


class JP240_OT_bow(Operator):
    bl_idname = "jp240.bow"
    bl_label = "活动弓预设"
    bl_description = "打开、合拢和解锁会还原金弧手动角度。上锁后可逐档收紧，自动插帧开启时会记录这一侧"
    bl_options = {'UNDO'}
    side: EnumProperty(items=SIDES)
    action: EnumProperty(items=(('OPEN','张开',''),('CLOSE','闭锁',''),('TICK','进一档',''),('FREE','解锁','')))

    def execute(self, context):
        w = wrist(context, self.side)
        if self.action == 'TICK':
            if not w['锁定'] or w['收紧档'] >= 8:
                self.report({'INFO'}, "请先闭锁，每侧最多 8 档")
                return {'CANCELLED'}
            w['收紧档'] += 1
        else:
            w.id_data.pose.bones['Bow.' + self.side].rotation_euler.z = 0
            w['开合角度'] = 118.0 if self.action == 'OPEN' else 0.0
            w['收紧档'] = 0
            w['锁定'] = self.action == 'CLOSE'
        refresh(context)
        if context.tool_settings.use_keyframe_insert_auto:
            record(context, self.side)
        return {'FINISHED'}


def mode_button(layout, side, mode, match=False):
    label, icon, _ = MODES[mode]
    op = layout.operator("jp240.switch", text=("手动", "手持", "腕部")[mode] if match else label,
                         icon='NONE' if match else icon)
    op.side, op.mode, op.match = side, str(mode), match


class JP240_MT_left(Menu):
    bl_label = "左铐 · 控制模式"

    def draw(self, context):
        for i in range(4):
            mode_button(self.layout, "L", i)


class JP240_MT_right(Menu):
    bl_label = "右铐 · 控制模式"

    def draw(self, context):
        for i in range(4):
            mode_button(self.layout, "R", i)


class JP240_PT_controls(Panel):
    bl_label = "JP240 · 物理版 V2"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "骨骼控制"

    @classmethod
    def poll(cls, context):
        rig = context.scene.objects.get(RIG)
        return rig is not None and rig.type == 'ARMATURE' and all("Wrist." + s in rig.pose.bones for s in "LR")

    def draw(self, context):
        ui = self.layout
        ui.use_property_decorate = False
        is_baked = baked(context.scene)
        if is_baked:
            ui.label(text="演示已烘焙，请用 01 调参" if context.scene.get("JP240_Demo") else "先释放缓存再编辑动作", icon='INFO')
        for side, title, _ in SIDES:
            w = wrist(context, side)
            box = ui.box().column(align=True)
            row = box.row(align=True)
            row.scale_y = 1.0
            row.operator("jp240.select", text=title, icon='BONE_DATA').bone = w.name
            row.operator("jp240.select", text="活动弓").bone = "Bow." + side
            row.operator("jp240.key", text="插帧", icon='KEY_HLT').side = side
            label, icon, _ = MODES[int(w["模式"])]
            row = box.row()
            row.scale_y = 1.0
            row.menu("JP240_MT_left" if side == "L" else "JP240_MT_right", text=label, icon=icon)
            row = box.row(align=True)
            row.label(text="贴合到")
            for mode in range(3):
                mode_button(row, side, mode, match=True)
            row = box.row(align=True)
            col = row.row(align=True)
            col.enabled = not w["锁定"]
            col.prop(w, '["开合角度"]', text="开合 °", slider=True)
            row.prop(w, '["锁定"]', text="锁定", toggle=True, icon='LOCKED' if w["锁定"] else 'UNLOCKED')
            row = box.row(align=True)
            row.prop(w, '["翻转角"]', text="翻转 °")
            row.prop(w, '["收紧档"]', text="收紧")
            if not is_baked:
                row = box.row(align=True)
                for key, text in (('OPEN', '张开'), ('CLOSE', '闭锁'), ('TICK', '进一档'), ('FREE', '解锁')):
                    op = row.operator("jp240.bow", text=text)
                    op.side, op.action = side, key
        a, b = (context.scene.objects.get(s + " · 端部") for s in "LR")
        if a and b:
            mm = 1000.0 * (a.matrix_world.translation - b.matrix_world.translation).length
            row = ui.row()
            row.alert = mm > 25.1 or mm < 18.0
            row.label(text="吊耳间距 %.1f mm" % mm, icon='DRIVER_DISTANCE')
            if mm > 25.1:
                row.label(text="超出链长", icon='ERROR')
            elif mm < 18.0:
                row.label(text="留意叠环", icon='ERROR')
        if is_baked:
            return
        row = ui.row()
        row.operator("jp240.key", text="双侧插帧", icon='KEYINGSET').side = 'BOTH'
        ui.label(text="无跳变接管请用「贴合到」", icon='INFO')
        header, box = ui.panel("JP240_bind", default_closed=True)
        header.label(text="绑定人物", icon='CON_CHILDOF')
        if box:
            state = context.window_manager.jp240_bind
            box.row().prop(state, "side", expand=True)
            box.row().prop(state, "role", expand=True)
            obj = anchor(context, state.side, int(state.role))
            if not obj:
                box.label(text="未找到对应跟随点", icon='ERROR')
                return
            box.label(text=obj.name, icon='EMPTY_AXIS')
            con = obj.constraints.get(BIND)
            if con:
                box.label(text=con.target.name if con.target else "目标已移除", icon='LINKED')
                if con.subtarget:
                    box.label(text=con.subtarget, icon='BONE_DATA')
                box.operator("jp240.bind", text="解除绑定并保留姿态", icon='UNLINKED').remove = True
            else:
                box.prop_search(state, "target", context.scene, "objects", text="目标")
                if state.target and state.target.type == 'ARMATURE':
                    box.prop_search(state, "bone", state.target.data, "bones", text="骨骼")
                    if not state.bone:
                        box.label(text="留空将跟随整个骨架", icon='INFO')
                box.operator("jp240.bind", text="保持位置并绑定", icon='LINKED').remove = False
            box.label(text="先贴合再绑定，绑定影响整段动画")
            box.label(text="请在 01 控制版绑定独立的人物骨架")


# JP240 控制版 · 物理参数。与主面板一起注册，数值存于控制骨架对象。
PHYSICS_KEYS = (
    "铐体质量 g", "链环质量 g", "铐体移动阻尼", "铐体旋转阻尼",
    "链条移动阻尼", "链条旋转阻尼", "摩擦力", "碰撞弹性", "手腕反馈",
)
PHYSICS_PRESETS = {
    "ALUMINUM": ("轻型铝铐", (106, 6, .24, .36, .24, .38, .35, .12, .50)),
    "STEEL": ("普通钢铐", (145, 7, .20, .32, .24, .38, .35, .12, .65)),
    "HEAVY": ("重型钢铐", (190, 9, .16, .27, .21, .31, .40, .10, .80)),
}


def physics_cache(scene):
    rig = scene.objects.get(RIG)
    if (scene.get("JP240_Demo") or not rig or rig.type != 'ARMATURE'
            or not scene.rigidbody_world or not all(k in rig for k in PHYSICS_KEYS)
            or not all(name in scene.objects for name in PHYSICS)):
        return None
    return scene.rigidbody_world.point_cache


def physics_preset_name(rig):
    for name, values in PHYSICS_PRESETS.values():
        if all(abs(rig[key] - value) < 1e-6 for key, value in zip(PHYSICS_KEYS, values)):
            return name
    return "自定义"


class JP240_OT_physics_preset(Operator):
    bl_idname = "jp240.physics_preset"
    bl_label = "应用物理预设"
    bl_description = "替换九项物理参数并回到第 1 帧校准。直接修改任一数值即可自定义"
    bl_options = {'UNDO'}
    preset: EnumProperty(items=tuple((code, name, f"单铐 {v[0]} g，单环 {v[1]} g")
                                     for code, (name, v) in PHYSICS_PRESETS.items()))

    @classmethod
    def poll(cls, context):
        cache = physics_cache(context.scene)
        return bool(cache and not (cache.is_baked or cache.is_baking or cache.use_external))

    def execute(self, context):
        scene = context.scene
        rig = scene.objects[RIG]
        name, values = PHYSICS_PRESETS[self.preset]
        scene.frame_set(1)
        for key, value in zip(PHYSICS_KEYS, values):
            # Preserve the original ID property type and its numeric UI limits.
            rig[key] = type(rig[key])(value)
        sync_start(context, prime=True)
        self.report({'INFO'}, f"{name}已应用，请从第 1 帧顺播")
        return {'FINISHED'}


class JP240_MT_physics_preset(Menu):
    bl_label = "物理预设"

    def draw(self, context):
        current = physics_preset_name(context.scene.objects[RIG])
        for code, (name, values) in PHYSICS_PRESETS.items():
            self.layout.operator("jp240.physics_preset", text=f"{name}    {values[0]} g / 铐",
                                 icon='CHECKMARK' if current == name else 'NONE').preset = code
        self.layout.separator()
        self.layout.label(text="直接改数值即可自定义")


class JP240_OT_physics_cache(Operator):
    bl_idname = "jp240.physics_cache"
    bl_label = "刚体缓存"
    bl_description = "烘焙或释放本场景刚体世界的缓存，包括同场景其他刚体。不会操作布料等其他缓存"
    release: BoolProperty(default=False, options={'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        cache = physics_cache(context.scene)
        return bool(cache and not (cache.is_baking or cache.use_external))

    def invoke(self, context, event):
        if self.release:
            return context.window_manager.invoke_confirm(
                self, event, title="释放刚体缓存？", message="同场景的其他刚体也要重新模拟。",
                confirm_text="释放缓存")
        return self.execute(context)

    def execute(self, context):
        scene = context.scene
        cache = physics_cache(scene)
        if self.release != cache.is_baked:
            self.report({'WARNING'}, "缓存状态已改变，请检查当前面板")
            return {'CANCELLED'}
        if not self.release:
            if not scene.rigidbody_world.enabled:
                self.report({'WARNING'}, "请先在场景属性中启用刚体世界")
                return {'CANCELLED'}
            scene.frame_set(1)
            sync_start(context, prime=True)
        try:
            # Deliberately target just this scene's rigid-body point cache.
            with context.temp_override(point_cache=cache):
                if self.release:
                    result = bpy.ops.ptcache.free_bake('EXEC_DEFAULT')
                else:
                    result = bpy.ops.ptcache.bake('EXEC_DEFAULT', bake=True)
        except RuntimeError as exc:
            self.report({'ERROR'}, f"刚体缓存操作失败，{exc}")
            return {'CANCELLED'}
        if 'FINISHED' not in result or cache.is_baked == self.release:
            self.report({'WARNING'}, "刚体缓存操作未完成，请检查场景缓存设置")
            return {'CANCELLED'}
        if self.release:
            scene.frame_set(1)
            sync_start(context, prime=True)
            self.report({'INFO'}, "已释放刚体缓存并回到第 1 帧")
        else:
            self.report({'INFO'}, f"已烘焙第 {cache.frame_start} 至 {cache.frame_end} 帧，请保存工程")
        return {'FINISHED'}


class JP240_PT_physics(Panel):
    bl_label = "物理参数"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "骨骼控制"
    bl_parent_id = "JP240_PT_controls"

    @classmethod
    def poll(cls, context):
        return physics_cache(context.scene) is not None

    def draw(self, context):
        ui = self.layout
        ui.use_property_decorate = False
        rig = context.scene.objects[RIG]
        cache = physics_cache(context.scene)
        locked = cache.is_baked or cache.is_baking or cache.use_external
        fields = ui.column(align=True)
        fields.enabled = not locked
        row = fields.row(align=True)
        row.menu("JP240_MT_physics_preset", text=physics_preset_name(rig), icon='PHYSICS')
        row.label(text=f"{cache.frame_start}–{cache.frame_end} 帧", icon='TIME')
        fields.separator(factor=.5)
        for idx in (0, 2, 4, 6):
            row = fields.row(align=True)
            if idx == 2:
                fields.label(text="阻尼 · 数值越小，回摆越久")
                row = fields.row(align=True)
            for key in PHYSICS_KEYS[idx:idx + 2]:
                label = key.replace("铐体质量 g","单铐 g").replace("链环质量 g","单环 g").replace("铐体移动阻尼","铐平移").replace("链条移动阻尼","链平移").replace("铐体旋转阻尼","铐旋转").replace("链条旋转阻尼","链旋转").replace("碰撞弹性","弹性")
                row.prop(rig, f'["{key}"]', text=label, slider=idx > 0)
        fields.prop(rig, '["手腕反馈"]', text="手腕反馈", slider=True)
        if cache.is_baking or cache.use_external:
            ui.label(text="正在烘焙" if cache.is_baking else "外部缓存只读", icon='INFO')
        elif cache.is_baked:
            ui.label(text="已烘焙，释放缓存后可调整", icon='LOCKED')
            ui.operator("jp240.physics_cache", text="释放刚体缓存", icon='UNLOCKED').release = True
        else:
            ui.label(text="改值后先重置，再从首帧顺播", icon='INFO')
            row = ui.row(align=True)
            row.operator("jp240.calibrate", text="重置物理", icon='FILE_REFRESH')
            row.operator("jp240.physics_cache", text="烘焙刚体缓存", icon='REC').release = False


PHYSICS_CLASSES = (JP240_OT_physics_preset, JP240_MT_physics_preset,
                   JP240_OT_physics_cache, JP240_PT_physics)


CLASSES = (JP240_PG_bind, JP240_OT_select, JP240_OT_switch, JP240_OT_key, JP240_OT_calibrate, JP240_OT_bind,
           JP240_OT_bow, JP240_MT_left, JP240_MT_right, JP240_PT_controls) + PHYSICS_CLASSES


def unregister():
    if hasattr(bpy.types.WindowManager, "jp240_bind"):
        del bpy.types.WindowManager.jp240_bind
    for cls in reversed(CLASSES):
        old = cls.__base__.bl_rna_get_subclass_py(cls.__name__)
        if old:
            bpy.utils.unregister_class(old)


def register():
    unregister()
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.jp240_bind = PointerProperty(type=JP240_PG_bind)


def focus_controls():
    # One-shot. The first draw populates panel categories in a live window.
    for win in bpy.context.window_manager.windows:
        if not win.scene.objects.get(RIG):
            continue
        for area in win.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            area.spaces.active.show_region_ui = True
            region = next((r for r in area.regions if r.type == 'UI'), None)
            if region:
                try:
                    with bpy.context.temp_override(window=win, area=area, region=region):
                        region.active_panel_category = "骨骼控制"
                except (RuntimeError, TypeError, ValueError):
                    pass
            area.tag_redraw()
    return None


if __name__ == "__main__":
    register()
    if not bpy.app.background:
        bpy.app.timers.register(focus_controls, first_interval=0.6)