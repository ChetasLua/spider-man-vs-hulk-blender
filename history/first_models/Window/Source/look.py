"""One render recipe for the native set and the relative cast assembly."""
import bpy
def look(s):
 s.frame_start=1;s.frame_end=131;s.frame_set(85)
 s.render.resolution_x=3840;s.render.resolution_y=1608;s.render.resolution_percentage=100
 s.render.fps=24;s.render.fps_base=1.001
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32
 s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.042
 s.cycles.max_bounces=5;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.transparent_max_bounces=7;s.cycles.volume_bounces=0
 s.cycles.sample_clamp_indirect=3.;s.cycles.volume_step_rate=1.2
 s.render.threads_mode='FIXED';s.render.threads=3
 s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.14
 s.render.image_settings.file_format='PNG';s.render.filepath='//Frames/Penthouse_';s.render.film_transparent=False
 s.unit_settings.system='METRIC';s.unit_settings.scale_length=1.

def window():
 for screen in bpy.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    space=area.spaces.active;space.overlay.show_overlays=False;space.show_gizmo=False
    space.region_3d.view_perspective='CAMERA';space.region_3d.view_camera_zoom=12
    space.shading.type='SOLID';space.shading.color_type='MATERIAL';space.shading.light='STUDIO'
    space.shading.show_cavity=True;space.shading.cavity_type='WORLD'
    space.clip_start=.01;space.clip_end=200.
