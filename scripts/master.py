s.frame_start=1;s.frame_end=3072
s.render.filepath='//renders/Film_'
s.cycles.samples=56
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.025
s.render.resolution_x=3840;s.render.resolution_y=2160
s.render.use_persistent_data=True
s.render.image_settings.color_depth='8'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=14
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
try:bpy.context.preferences.filepaths.file_preview_type='NONE'
except (TypeError,AttributeError):pass
bpy.ops.file.pack_all()
for f in fonts.values():
    if not f.packed_file:f.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(root/'work'/'Workshop.blend'),compress=False)
print('Workshop ready',len(s.objects),sum(len(m.polygons) for m in bpy.data.meshes),flush=True)
