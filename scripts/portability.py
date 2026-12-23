"""Keep working-machine paths out of the saved UI and packed preview metadata."""
from pathlib import Path
import bpy
def prepare_for_sharing():
    # Factory Shading workspace retains the machine's Documents directory even
    # in background mode. The browser can start beside the project instead.
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type!='FILE_BROWSER' or space.browse_mode!='FILES' or not space.params:continue
                space.params.directory=b'//'+b'./'*166
                space.params.directory=b'//'
    # Image.filepath and ImagePackedFile.filepath are independent in Blender.
    studio=Path(__file__).resolve().parents[1]
    incoming=Path(bpy.data.filepath).parent if bpy.data.filepath else studio/'Cast'
    dest=Path(globals().get('share_location',studio))
    import os
    for image in bpy.data.images:
        if image.source!='FILE':continue
        tail=Path(image.filepath).name
        parents=[studio/'assets'/'portraits',studio/'assets'/'cloth',studio/'renders'/'Photographs'/'Share']
        match=[p/tail for p in parents if (p/tail).is_file()]
        assert len(match)==1 and image.packed_file,(tail,match)
        image.filepath_raw='//'+'./'*166+tail
        image.filepath_raw='//'+Path(os.path.relpath(match[0],incoming)).as_posix()
        for desc in image.packed_files:
            desc.filepath='//'+'./'*166+tail
            desc.filepath='//'+Path(os.path.relpath(match[0],dest)).as_posix()
prepare_for_sharing()
