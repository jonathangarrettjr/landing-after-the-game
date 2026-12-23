"""Two supplementary views of the band from the stage apron.

Run inside Blender to make the plates. Run with system Python and 'print'
to develop them. There is no save operation on the Blender file.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / 'work' / 'wings'
CAMERAS = {
    # Frame, camera, target, focal length, aperture.
    '01_Low_Notes': (2669, (.537, -16.164, 2.635), (2.774, -18.988, 2.401), 49.24, 4.25),
    '02_Both_Sides': (2762, (-1.84, -15.362, 2.245), (.953, -18.469, 2.399), 42.615, 6.45),
}


def exposure():
    import bpy
    import runpy
    from mathutils import Vector

    options = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if set(options) - {'cpu', 'small', 'overwrite'}:
        raise ValueError('Options are cpu, small and overwrite.')
    existing = sys.argv
    folder = RAW.with_name('wings-small') if 'small' in options else RAW
    try:
        # Use the production camera and colour settings. Leaving out frame
        # ranges sets up the renderer without starting the animated film.
        settings = ['@' + folder.name, 'instances', 'still', 'best', 'sixteen', 'samples=206']
        sys.argv = [str(HERE / 'negative.py'), '--', *settings, *options]
        runpy.run_path(str(HERE / 'negative.py'))
    finally:
        sys.argv = existing
    scene = bpy.context.scene
    for marker in list(scene.timeline_markers):
        if marker.camera:
            scene.timeline_markers.remove(marker)
    scene.frame_start, scene.frame_end = 1, 3072
    data = bpy.data.cameras.new('From the wings')
    data.clip_start, data.clip_end = .042, 2400
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    camera = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(camera)
    for name, (frame, eye, target, lens, aperture) in CAMERAS.items():
        plate = folder / (name + '.png')
        if plate.exists() and 'overwrite' not in options:
            continue
        scene.frame_set(frame)
        scene.camera = camera
        camera.location = eye
        axis = Vector(target) - Vector(eye)
        camera.rotation_euler = axis.to_track_quat('-Z', 'Y').to_euler()
        data.lens = lens
        data.dof.focus_distance = axis.length
        data.dof.aperture_fstop = aperture
        scene.render.filepath = str(plate)
        print(name, frame, flush=True)
        bpy.ops.render.render(write_still=True)


def develop():
    import grade
    from PIL import Image
    grade.cv.setNumThreads(3)
    grade.PORTFOLIO = RAW / 'prints'
    for name, (frame, *_) in CAMERAS.items():
        image = RAW / (name + '.png')
        with Image.open(image) as plate:
            assert plate.size == (3840, 2160)
            assert int(plate.info['Frame']) == frame
            assert plate.info['Camera'] == 'From the wings'
            assert int(plate.info['cycles.ViewLayer.samples']) == 206
        grade.print_one(image, '--replace' in sys.argv)


if __name__ == '__main__':
    if sys.argv[1:2] == ['print']:
        develop()
    else:
        exposure()
