# Rebuild the Landing

The published **The Landing After the Game.blend** opens on the balcony at frame 1804. It contains the models, two scenes, cameras, fonts, surface maps, four proof prints, the historical notes and the stereo score. The source tree is for people who want to rebuild or change those parts.

Use a fresh copy of the source folder when building. Keep the finished movie and the working file you edit outside it. The commands below use the files supplied here. Rendering and scoring work offline once the software is installed.

## Software and storage

- The production workstation ran Blender 5.3.1 in background mode, external Python 3.14.11, FFmpeg 9.0.2 and an RTX 3080 with 10 GB of VRAM. It had 32 GB of system RAM. The full scene is demanding, especially in rendered view.
- Use Blender's bundled Python for scene work. The separate Python environment handles audio, texture preparation, color, encoding and reports. The external package versions used here are in `requirements.txt`. The entry point needs Python 3.11 or later. Use Python 3.14 for the closest match to the production environment.
- Budget about 130 GB of free disk space for the complete build. The working meshes, raw stills, source PNG sequence, audio stems and encoded takes are separate. A packed project alone needs much less space.
- The checked-in script commands use `-b --factory-startup --python-exit-code 1`. Blender Bridge, online render farms and third-party Blender add-ons are unnecessary. The optional walking examples use the glTF import and export tools that shipped with this version of Blender.

### Windows PowerShell

Open a terminal in the folder containing `studio.py`. The following commands create a local virtual environment. The dependency installation needs network access unless you already have those packages.

```powershell
py -3.14 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
$env:BLENDER = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $py studio.py doctor
```

If Blender is on the system path, the environment variable can be omitted. On macOS or Linux use a virtual environment and replace `& $py` with its Python executable. The build has been tested on Windows. Rendering times, denoising and exact pixel values can change on other machines.

## A 1∶250 architectural model

[Open the small study](Examples/The%20Landing%20-%20Table%20model.blend) to examine the building in Blender without generating the full set. The file opens on the river side. Press Space to go around the table, or enter frame 506 to see the roof raised. Turn viewport overlays on to select parts of the building.

To regenerate it using only Blender and the source tree, run this from the repository root.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/landing.py -- tabletop
```

With the Python environment above, `& $py studio.py table --threads 4` also reopens and checks the model and writes four previews. Both commands build the same file under `Study`. They leave the copy in `Examples` unchanged. Use one of those commands before `& $py studio.py orbit --threads 4` to make the silent MP4. Rendering 576 frames on the CPU can take hours. The orbit step reuses complete, valid frames from `work/table-roll` on a restart.

This study shares the architectural modules, sign-fitting code and surface layout with the full model. A single parent with scale 0.004 controls the size. The paint, etched water, display base and extending brass guide rods are features of this miniature. Only the two concentric roof levels above the main hall rise. The staff flags use a single instant of the wind field. The study omits neighboring blocks, boats, people and show lighting.

## First look

```powershell
& $py studio.py model
& $py studio.py preview --frames 109 428 1176 1804 2448 2968
```

The first command builds `work/Workshop.blend` from the architectural modules, character patterns, population and staging instructions. It fits the shared head boundaries and sets the animated footing, camera rigs, focus curves and still tripods in `work/Performance Master.blend`. The second command writes 960 × 540 test frames into `work/preview`. Open the performance master to edit the cameras or rehearsal marks. Save a separate copy before experimenting.

For any step use `--dry-run` to see the underlying commands. The launcher runs ordinary Python files. It leaves the working data in `work`. Run scripts without Python's `-O` option so the validation assertions stay enabled.

## A drawing at the scale of the scene

Use the two commands below after the model step to reproduce the [Northbank drawing](gallery/Northbank.png). Run them from the source root. The first reads the performance master into a blank Blender session, evaluates the architectural modifiers and writes triangle data under `work/orthographic`. It leaves the scene file untouched. The second projects those triangles from the river and from above. Both panels share the same horizontal coordinates. For a quick draft, add `1` to the second command. To change only the labels, edit `annotate` in `drawing.py` and run the second command with `letter`.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/orthographic.py -- "Performance Master.blend"
& $py scripts/drawing.py
```

The elevation looks inland, perpendicular to the central quay. Each 100 pixels represents 20 model metres in the full image. The plan includes a north arrow. The drawing uses flat colors and light outlines in place of the night materials. The 2017 aerial helped position the buildings. Heights and many roof details are estimates. See [Sources.md](Sources.md).

## Sound, stills and editable edition

```powershell
& $py studio.py sound
& $py studio.py photos
& $py studio.py pack
& $py studio.py audit
& $py studio.py sleeves
& $py studio.py wardrobe
& $py studio.py performance
& $py studio.py neighbours
& $py studio.py cast
```

- **Sound** runs the 64-bar arrangement through the instrument library, prints the band mix, places the room and footsteps, then writes a stereo 48 kHz, 24-bit WAV to `renders`. `work/audio/take2/session.json` contains the timed performance events. The foreground shoe cues in `scripts/steps.json` come from the evaluated animation and camera track. When editing a walk, compare this file against `work/heel-marks.json` after `audit`. To hear the new timing, copy the new cue list into `scripts/steps.json` in a working copy and rerun `studio.py sound --replace`. Update the audio strip in the edit or repack the project to hear those changes in Blender.
- **Photos** uses cameras 1 through 4. The `album` step extends the set to 18. The principal four use a 224-sample limit in Cycles. The other 14 use a 192-sample limit. Use `photos --numbers 3 12` for selected plates. Raw 16-bit stills go to `work/photosRaw`. Graded PNGs and full-resolution JPEGs go to `renders/Photographs` and its `Share` folder.
- **Pack** requires the first four JPEGs and the WAV. It creates a separate delivery file, then reopens it. `check` repeats that test without rebuilding. The output is **The Landing After the Game.blend**. Its two scenes share objects. Editing a set in one affects the other. The 48 kHz score has 6,144,000 stereo frames. The isolated playback test reproduced those samples exactly. Blender 5.3.1 repeated the final 1,024 samples beyond the timeline in its diagnostic WAV mixdown. The movies use the original WAV cut to picture.
- **Audit** writes data under `work`. See `census.json` for geometry and sharing, `geometry.json` for mesh checks, `cycles.json` for necklines, jewelry, caps, cuffs, eye alignment and skirt motion, `cuffs.json` for a second check of the knit after the skeletons move, and `camera-path.json` for all 3,072 lens positions. Run `python scripts/map_tour.py` after the audit to draw the camera tracks. This replaces `gallery/Route.png` in your working copy. Counts of source meshes, linked placements and evaluated geometry represent different quantities.
- **Wardrobe** checks the lower shirt panels on all 1,116 visitors and staff. The script compares each pose against the upper trousers or skirt and tests the facing direction of the cloth. It measures the centre seams on 20 rigged visitors wearing jeans or shorts. The [inside leg check](scripts/inside_leg.py) looks for intersections between non-adjacent triangles from the waistband to the upper thighs. The five people on the entrance steps also have an extra pass during the climb. For the 643 pairs of jeans the script follows the lower legs at quarter-frame intervals. It measures widening towards the shoe and checks for intersections between the shins, socks, shoes and opposing cuffs. The wristwear and crossbody tests step through half frames. They include the watch crystal, metal case, strap, stitching and bag hardware. The [hair clearance check](scripts/locks.py) follows the combed strands and moving locks against clothing, arms, hands and bags. It samples each crowd member four times per frame and checks the stage performers before and after smoothing. For the same views before and after fitting, see the [process notes](gallery/Process.md).
- **Performance** tests the instrument and microphone positions without rebuilding the full site. The vocal check looks for folds crossing each other at the wrist and measures the clearance between the microphone grille and the face. The key check uses twelve samples per frame, including the return stroke. The checks at the riser include seat support and shoe height above each moving pedal. The mouth test distinguishes a surface crossing from the attachment of the lower teeth and tongue.
- **Sleeves** checks the cast at the start of each frame and again one quarter, one half and three quarters of the way through. At 24 fps these samples are 1/96 second apart. The first 15 batches cover 1,076 supporting figures. The last batch covers 45 featured people, including the band. Each check compares triangles on the bare arms and hands with triangles on the wearer's clothing. For the 1,116 spectators and staff, this also tests any wristwear, waist, legs and bags. The test permits contact where the arm leaves the sleeve. It does not test the space between two different people or cover everything that can happen between frames. The command exits if any unexpected contact appears.

- **Neighbours** compares the surfaces of two fans after evaluating their motion. The sampling list in `scripts/neighbours.json` covers the promenade, the route inside and the courtyard. Each row gives two fan numbers, the frames and a rough height in pixels used to choose the sample. An array in the frame list gives an inclusive range, optionally with a step size. The list includes extra samples beside people whose positions changed, even away from the camera. The script uses the saved list if you edit the scene, so you can check an adjustment on the same frames. It reports any intersections by pair, contact region and frame. It cannot tell whether a contact was intentional.
- **Cast** makes `Cast/Two Fans.blend`, a portrait and two GLB files. Each GLB has an armature and corrective morphs. Reimport checks compare surface vertex locations in both directions at integer samples, allowing for UV and material splits. Skin and cloth shading are simplified for exchange. The original .blend holds the editable materials and absolute shape keys.

### Movement checks

The checks above write these reports under `work`.

| Report | What it measures |
|---|---|
| `face-motion.json` | Changes in the distance from crown to chin, width across the cheeks, head depth, distance between the outside corners of the eyes and height relative to width. [The report](scripts/head_motion.py) uses the same marked vertices on every frame. |
| `cafe.json` | Body geometry against nearby fixtures at 36 occupied seats |
| `rim-fit.json` | Four of those diners, tested at quarter frames after adjusting the table rims and one chair |
| `rail-00.json` to `rail-11.json` | Test selected fittings against 323 standing visitors and six people in motion. Run 09 includes the position of each shoe relative to the stair edges. See `handrail.py` for the fixture list, whole-frame ranges and exclusions. |
| `plaza-inlays.json` | Clearance above decorative stone bands on the promenade |
| `stationary.json` | Body motion in the dock shot with camera motion removed |
| `denim-*.json` | Trouser shape and footwear checks over one cycle for each person in jeans. The `rearward_mm` value is negative when all edges run from calf towards foot. |
| `drape-*.json` | Lower panels, trim, waist, hem and centre seam |
| `bands-*.json`, `satchels-*.json` | Wristwear and bags in 24 groups |
| `performance-*.json` | Keyboard strikes, microphone grip, drumsticks and cymbal contact |
| `soundboard_test.json`, `riser_test.json` | Stringed instruments, stands, pedals and drum hardware |
| `welt_test.json`, `vowel_test.json` | Boot openings and mouth movement |
| `exchange/Georgia-skin.json`, `exchange/Florida-skin.json` | Vertex positions, hair, cap, studs and edge lengths in the GLB motion between the encoded poses |
| `locks-01.json` through `locks-08.json`, `locks-fitted.json` | Full cycles on 1,116 people and quarter-frame positions on the individually adjusted styles |
| `heel-marks.json` | Nearby footsteps timed to the shoe animation with range, camera-relative direction and pavement type |
| `portrait.json` | The two walkers, including the crown of the cap, hair near the nape, ponytail and earrings |
| `river-check.json` | Travel speed of six people moving along the quay, the five hoists and the flag loops |
| `promenade.json` | Half-second changes in sampled body points for 130 visitors at fixed places along the river |
| `sleeves.json` | Arm and hand contacts with the shirt on 45 people. The category **Sealed** means a closed surface at the sleeve opening, where the arm passes through by design. |
| `passing-01.json` to `passing-38.json` | Contact tests for selected pairs of nearby fans. Each sample covers both people on one frame. |
| `crowd-01.json` to `crowd-15.json` | Both arms and hands against each person's own clothes on the supporting cast |
| `river-feet.json`, `close-feet.json` | How far a shoe moves horizontally between frames when the sole stays near the local ground over three samples on a riverfront walking route |
| `buttons.json` | The distance from the base and front of each stage fastener to the fabric beneath it |
| `shoulder.json` | The vocalist’s and bassist’s hair against the moving upper body |
| `hardware.json` | Hands and fretboards, sampled paint and pickup clearance and 12 moving dock lines |

To repeat the 12 seconds around the flags after the audit, run the command below from the root of the working copy. It saves a second measurement in `work/quay4.json`.

```powershell
& $env:BLENDER -b --factory-startup --python-exit-code 1 -P scripts/promenade.py -- quay4 "work/Performance Master.blend" 553 840
```

### Title cards

Run `& $py studio.py covers --threads 4` after `photos` to set type on the balcony, aerial and river views. The new project in `Publishing` has three cameras at frames 1, 2 and 3. Select a text object to edit the title. The photographic background appears in rendered view. The Blender print step renders 3840 × 2160 PNGs and matching JPEGs under `Publishing/Covers`.

### Checking an exported walk

The cast command compares each model with the same file imported into an empty Blender scene. It also runs [a small independent reader](scripts/walk_reader.py) written for these two files. This second check interpolates the rotations, skin and shape changes at quarter frames. With the source points from the cast command it can also check the landmarks on the head. Both checks assume a player that supports skinning and the full set of animated morphs.

If you have the example GLBs but no local Blender build, use the following commands from the source directory. Set the folder to the location of the downloaded walks. This checks the joint data, meshes, embedded maps, movement between frames and return to the initial pose. Source comparisons and landmark checks require the cast command.

```powershell
& $py scripts/walk_reader.py Georgia --folder ../Cast
& $py scripts/walk_reader.py Florida --folder ../Cast
```

### Optional motion study

After building the cast and audio, run `& $py studio.py study --gpu --threads 6` to render the two supporters in a separate lighting studio. This is a 16-second sequence of 384 native 3840 × 2160 frames, with a limit of 30 Cycles samples per pixel. The five angles use the same skeletons, strides, hair and clothing as the approach to the stage. The studio and GLB examples use the moving belts and leave the extra pavement corrections in the city scene. The last eight bars of the band mix play without the courtyard acoustics. The command above uses OptiX. Omit `--gpu` to render the study on the CPU, which may take a day or more. Intermediate images are 16-bit PNGs under `work/duet/final`. A valid completed image is skipped on a restart. The finished file is `Cast/Two Fans - Motion study.mp4`.

When checking the walkers, use the **evaluated** mesh. The raw mesh scan highlights edges of the legs and linings on 16 walkers. Those shapes compensate for the later rotation of the bones. The [follow-up check](scripts/flexcheck.py) measures the same edges after the skeleton moves, at quarter-frame intervals through the stride and the climb. The five people going up the entrance steps also have an editable Smooth modifier restricted to the fabric around the thigh. See [the motion report](gallery/movement.json).

## Film

```powershell
& $py studio.py expose
& $py studio.py finish
& $py studio.py screen
```

**Expose** is the expensive step. It writes 3,072 native 3840 × 2160, 24 fps source frames, grouped by 19 camera rigs. To test just the three-second guitar shot, use `expose --shots 16`. Rerun `expose` to resume a partial sequence in its original location. The command records the source filename, modification time and byte size in `work/reel` and checks image completeness. It does not replace completed PNGs. A file named `work/reel-hold.txt` requests a stop at the next batch boundary. Rename that file before resuming. Keep the source .blend unchanged during rendering. Start a different source directory for a new take after a model change.

**Finish** checks frame integrity, applies temporal cleanup, grading, opening type and fades, then encodes each take. It joins streams, adds chapter markers and multiplexes the score. The 27-second cut uses the uninterrupted camera move across shots 13 through 15. The 1080p version derives from the complete master. A normal F12 render in Blender gives a clean frame before these finishing steps. Running **screen** tests movie duration, stream timing, chapter boundaries, decoded frames and audio synchronization.

`--replace` on a step that creates a named output permits regeneration of that output. It never erases a recorded film sequence. If the source images change, make new proofs before packing. Records in `work/logs/reel-times.jsonl` describe frame timing. `python scripts/render_report.py --progress` reads a partial run.

### Checking the first eight seconds

After **audit** and **finish**, run `& $py scripts/opening.py`. The check reads the encoded first shot by default. To inspect the assembled film, run

```powershell
& $py scripts/opening.py 'renders/The Landing After the Game - 4K.mp4'
```

The test follows the bridge end post and the gap between lines of lettering on two gables. It reads all 192 frames. The first 20 include a fade from black, so the tests for color and contrast start at frame 21. Per-frame readings go into `work/screening/opening.json`. See the [summary from the original film](gallery/opening.json) for definitions. The thresholds depend on the framing, colors and lighting. If you change these, check the new composition by eye.

After finishing the movie, `& $py scripts/postcard.py` builds a silent preview for the repository. It uses six two-second excerpts. Every second source frame is retained. If you change the camera timing, use `--starts` with the desired first frame numbers.

### Optional lossless compression for distribution

The [repacking script](scripts/compact.py) reads a compressed Blender project and tries two compression levels on each block. It writes a separate file, reads the result back and compares the uncompressed content byte by byte. It also reports the digest of the uncompressed stream. That digest differs from the checksum of the file on disk. The script uses the standard library in Python 3.14 or later. It expects the seek table format of the original Windows build. It leaves the original project in place.

```powershell
& $py scripts/compact.py 'The Landing After the Game.blend' 'Landing compact.blend'
& $env:BLENDER --background --factory-startup --disable-autoexec 'Landing compact.blend' --python-exit-code 1 --python scripts/verify_edition.py -- portable
```

Use the full path to Blender in the second command if you skipped the environment variable. Keep both files until you have checked the new copy. Use a fresh output name each time.

## Where to edit

| Change | Files in `scripts` |
|---|---|
| Assembly and materials | `landing.py`, `finish.py`, `fabric.py`, `components.py` |
| Roof, quay, entrances and galleries | `roofs.py`, `pavilions.py`, `entry2018.py`, `gallery.py`, `inside.py`, `signwriter.py`, `typeset.py` |
| Bridge, boats and skyline | `through_truss.py`, `fleet.py`, `berths.py`, `riverwind.py`, `city.py`, `skyline.py`, `water_street.py` |
| Crowds and clothing | `audience.py`, `patrons.py`, `actor.py`, `tailor.py`, `clearance.py`, `sidefit.py`, `social.py`, `railspace.py`, `concourse.py`, `handrail.py`, `armhole.py`, `inlay.py`, `marks.json` |
| Jackets and brasswork | `suede.py`, `stagecloth.py`, `buttons.py` |
| Skin, hair, caps and grips | `portrait.py`, `complexion.py`, `facefilm.py`, `falls.py`, `cap.py`, `wrists.py`, `carpal.py`, `deltoid.py` |
| The cup gesture | `toast.py`, `joint_space.py`, `paper_cup.py`, `supporting_grips.py` |
| Hairline, long hair and hoods | `trimline.py`, `headroom.py`, `crown_grain.py`, `forelocks.py`, `rolled_hood.py`, `fleece.py` |
| Shirt patterns and fit | `matchday.py`, `drape.py`, `bias.py`, `neckband.py`, `needlework.py` |
| Legs and accessories | `denim.py`, `trouser.py`, `trouser_test.py`, `pockets.py`, `webbing.py`, `shoulder_bag.py`, `bracelets.py`, `timepiece.py` |
| Close faces | `patina.py`, `combing.py`, `enamel.py`, `barber.py`, `sweep.py`, `vowels.py` |
| Animation | `skeleton.py`, `footing.py`, `treads.py`, `plant.py`, `ascent.py`, `motion.py`, `hatpin.py` |
| Sleeve openings and bent legs | `sleeve_fit.py`, `round_yoke.py`, `leg_fit.py` |
| Finger shapes, grip and screens | `fan_hands.py`, `contact_fit.py`, `viewfinder.py`, `hand_audit.py` |
| Stage and live cues | `concert.py`, `backline.py`, `stage.py`, `night.py`, `footlights.py`, `fingerboard.py`, `luthier.py`, `suede.py`, `opposition.py` |
| Camera path and stills | `tour.py`, `folio.py`, `shots.json` |
| Hands, keys, pedals and strings | `soundcheck.py`, `encore.py`, `soundboard.py`, `binding.py`, `kitroom.py`, `downbeats.py` |
| Rendering and delivery | `deck.py`, `pedal_check.py`, `negative.py`, `shoot.py`, `edition.py`, `conform.py`, `premiere.py`, `jackets.py` |
| Score | `northbank.py`, `players.py`, `console.py`, `place.py`, `shoe_cues.py`, `footsteps.py`, `soundstage.py` |

The film, the photographs and the packed project share one cast and the same finished geometry. The working files pass through several stages. The last step fits the crowd, adjusts spacing beside the handrails and replaces the block models west of Hogan Street. The script for the movie uses shot-specific shutter intervals, adaptive sampling limits of 18 to 34 samples per pixel and a 16-bit PNG sequence. For interactive renders, the packed Blender project uses one set of defaults for each scene. Expect small differences in geometry ordering, noise and highlights on a fresh build.

### Hands above the crowd

At frame 1897 you can see the cheering fans from the stage. Frame 2422 is a useful view from behind. The [studio comparison](gallery/Process.md#hands-above-the-crowd) isolates five of the fans.

In [applause.py](scripts/applause.py), `supporter_segments` sets one pair of lengths per person. `supporter_arm` moves the shoulder, rotates the upper arm, then turns the forearm about its hinge. `supporter_hand` chooses a finger pose and the amount of wrist rotation. `record_phone` limits the reach of the phone hand before the fingers wrap around the case. Rebuild the model to change the baked performance. For direct edits in Blender, select a fan, choose a motion shape key and use the vertex groups for the arm and fingers.

After building the master, run this measurement on the finished characters. It follows both hands through one cycle at four samples per frame. The centre of the first sleeve ring stands in for the shoulder. The reach to the furthest finger changes as the arm bends. The report in `work/overhead.json` gives measurements on the moving surface.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/salute_test.py -- "Performance Master.blend" div=4
```

To check the space between all 1,116 visitors and staff, run the next four commands in order. The first two measure the hand, arm, head and body surfaces in Blender. The third checks when their occupied spaces can overlap. The last compares the animated triangles for the remaining pairs and times. A failing check leaves the contacts and frame numbers in `work/crowd-contacts.json`.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/crowd_bounds.py -- "Performance Master.blend"
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/crowd_bounds.py -- "Performance Master.blend" walking
python scripts/crowd_pairs.py
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/passing.py -- 1 "Performance Master.blend" timeline require
```

People who stay in one place have repeating gestures. The check measures one cycle per person and uses those periods to compare simultaneous poses. It also tests ten later frames for unexpected differences. For walkers, escalator riders and river taxi passengers, it samples every visible frame along the route. A walker can appear in more than one shot. The position table keeps the intervening frames empty so the two appearances retain their actual timing. The test covers the film at whole frames. It cannot rule out contact during the shutter interval, self-intersections within a single character or contact with scenery.

### Inspecting the cup and sleeves

At frame 105, isolate Fan 864 and her armature to see the raised cup. The object named Fan 864 includes the fingers, cup, drink and clothing. The camera build starts by fitting the hand around the cup in local coordinates. It adjusts the elbow and hand channels and stores the remaining fabric motion on the character. The same shoulder and forearm lengths are used before and after each change. The other drinkers use their own shape keys.

For the collar, follow `seam()` in `fleece.py`. The hood and the rib share positions along the back of the neckline. On the sleeveless figures `deltoid.py` links the shoulder to the open boundary of the anatomical arm with new faces. The added triangles use the existing vertices so that each shape key still has the same vertex order.

To make a separate editable orbit in `Cast` after building the camera master, run `& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/raising.py`. The camera and lights are animated for two cycles. Render frames 1–244 as an image sequence at 24 fps for the silent study.

Four small checks use a saved camera master. Each takes the output stem, step and one or more fan numbers. The step is measured in quarter frames with `div=4`. To inspect a custom build with a different name, supply `scene=YourFile.blend` for a file inside `work`.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/toast_test.py -- grip 1 864 div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/neckline_test.py -- sleeve 1 215 506 864 871 div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/shoulder_join.py -- upper 1 391 977 1111 div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/spectator_grip_test.py -- cups 1 28 337 550 871 div=4 require
```

### Room at the rail

After moving a cup or changing a sleeve, check what happens to the people standing nearby. Here are two tests for the courtyard and balcony groups. The first measures 15 pairs of people in every frame and estimates a minimum gap along one axis in three places. The second checks three people against the nearby fixtures at four samples per frame. Both commands use the file already in `work`. They write `passing-sweep.json` and `gallery-00.json` there.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/passing.py -- 1 "Performance Master.blend" sweep require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/handrail.py -- 0 "Performance Master.blend" gallery quarter require limit 483 659 660
```

### Hands near the balcony rail

For the full [gallery check](gallery/RailSpace.png), use the twelve batches below. Blender loads the nearby fittings and the people for each batch. The script enables the finished hand and phone geometry in the test session. It checks the switchback treads in batch 9. The last command samples the final placements at 16 instants per frame.

```powershell
foreach ($group in 0..11) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/handrail.py -- $group "Performance Master.blend" rail quarter require
    if ($LASTEXITCODE -ne 0) { throw "Check the rail at group $group" }
}
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/handrail.py -- 4 "Performance Master.blend" last fine require limit 627 628 673 697 735 749 756 783 1063
```

The offsets in [railspace.py](scripts/railspace.py) move people and their attached portraits together. They are in millimetres in FINISH_MM. If you alter a pose near the rail, run the check for both the rail and the surrounding people. The neighbour search earlier in this guide includes the moving fans.

## Optional texture work

The denim and shirt textures ship with the kit. For the logic behind the twill and diagonal creases see `sewing.py`. The lighter and darker ridges on the shirt front, back and sleeves come from a second UV chart called **Seam tension**. See `pressure.py` for the pattern and `bias.py` for how the chart follows the garment.

The supplied skin crops, morph arrays, iris maps, fabric and original facial reference sheets are ready to use. Their source and credit information are in [Sources.md](Sources.md). To study the atlas preparation, see `headmaps.py` and `sleeveblocks.py`. They can read the [CC0 system asset archive](https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip) from `work/input/MH-CC0.zip`. The archive for the production build had SHA-256 `b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107`. It is unnecessary for a normal build. Use a separate working copy for texture development. The original manifest checks will flag any deliberate differences.

## Final fittings

To follow a gesture through the crowd, start with the number in the Blender object name. The [measurement script](scripts/muster.py) records both arms and legs, as well as the front, back and sides of the shirt. Its output gives the frame for each extreme. An arm measurement starts inside the sleeve and ends at the wrist or the most distant point on the hand. These are estimates from surface loops. Inspect the moving mesh in addition to the measurements, especially with long sleeves.

A useful example is the raised arm of Fan 169. Check the elbow from behind, then watch the opposite side of the shirt as the shoulder goes up. [The last cloth pass](scripts/fall.py) follows the waistband underneath. For a hand that changes direction, try Fan 80. [The clapping motion](scripts/cadence.py) adjusts the elbow and wrist as the palms come together. For distant gestures, [the finger test](scripts/knuckle_test.py) follows the finished hands on 141 cheering and dancing fans. Each hand has 1,673 points including the ring at the wrist. The script traces the connected surface of the fingers and palm and checks for self-intersections. For 250 bare wrists it checks that all 12 edges along the join have a face on either side. On the remaining 32 hands it checks that the wrist stays tucked into the long sleeve. The report covers 54,560 hand poses at four samples per frame.

Run the commands below from the source directory after building the camera master. Each reads `work/Performance Master.blend`. They can take several minutes each and read much of the cast into memory, so run them one at a time. The first command writes `work/wardrobe.json`. The following four check the shirt hem, skirts and shorts, hands against heads and opposite arms, and finger placement. Both hand tests turn on the finished fingers. A failed assertion with `require` calls for inspection of the indicated poses.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/muster.py -- out=wardrobe
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/drape_test.py -- hem "scene=Performance Master.blend" folds require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/linings.py -- div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/gesture_fit.py -- all div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/knuckle_test.py -- div=4 require
```

### The polo shirts

For short sleeves and sleeveless tops, the [armhole test](scripts/armhole_test.py) measures the position of the whole skin edge inside each opening. The figures in `underlap.json` cover 1,814 arms. For each side it records minimum depth and the frame of that reading, minimum side clearance and frame, the sample count and minimum depth relative to the centre plane. Distances are in millimetres. The other 428 arms have long sleeves. Their wrists are part of the separate clothing test.

Each of the 55 polo shirts has three buttons. The [strip behind them](scripts/placket.py) has two edges that turn into the cloth. The [test](scripts/placket_test.py) follows each button against the shirt and strip. It also checks the two folds of the collar and takes a closer look at the sleeve of Fan 1027. In [the side view](gallery/Stitching.png), look for the three white points along the chest and the angle of the sleeve as the right arm turns.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/placket_test.py -- "Performance Master.blend" stitching div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/armhole_test.py -- "Performance Master.blend" div=4 require
```

### At the tables and on stage

[Tableside](scripts/tableside.py) gives each seated person a leading hand. A second hand moves more quietly or settles next to the knee. The last motion key repeats the rest pose. For a check against dishes and furniture, include the census from the same version of the set. Choose `allseats` in [cafe_test.py](scripts/cafe_test.py) for a quarter-frame pass over all 36 people in the restaurants.

The musicians have a separate [costume pass](scripts/costume.py). It fits the hems to the belt and drapes the straps over the moving coat surfaces, keeping the adjustable buckle and sewn edges together. The rest of the stage and the cast can remain hidden in the fitting scene. The last command looks at all five performers and compares the leather, bindings and clasps on the guitar and bass with the appropriate garment. The strap ends stay at the instrument mounts.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 "work/Performance Master.blend" -P scripts/census.py -- dining
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/cafe_test.py -- "Performance Master.blend" dining-rows conversation allseats
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/jacket_test.py -- "Performance Master.blend" costumes div=4 require
```

### The line from shoulder to wrist

At frame 49, select Fan 1027 and look across her right sleeve in profile. The [fitting photographs](gallery/Straight.png) show the cuff, two points inside the upper arm and the tip of the elbow. In the old pose, the centre of the cuff sat off the line through the arm.

- [Hinge](scripts/hinge.py) fits the two sides of each seated person. The sleeve edge follows the upper arm and the elbow stays rounded.
- [Flexion](scripts/flexion.py) works on the additional arms in [the fitting list](scripts/flexion.json). The list identifies the side that needs work. Rigged limbs use [the posed joint transforms](scripts/joint_space.py) to write the changes back into each shape key.
- [Underarm](scripts/underarm.py) shapes the cloth where it gives against the ribs. It includes individual allowances for the tight turns on a few clapping and dancing poses.

To measure one person, run the first command below. Each entry in `work/speaker.json` covers one arm. Values under `maximum` are paired with the frame when the reading occurred. The 10 locations are surface estimates. A large offset on a long sleeve can come from loose fabric. Review the shape in two views before changing a pose. For a full check, follow with the loop over seven groups. The right and left sides of the five musicians are included in the first group.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/hinge_test.py -- out=speaker 1027 div=4
foreach ($i in 1..7) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/hinge_test.py -- "out=elbows$i" "group=${i}:7" div=4
    if ($LASTEXITCODE) { throw "Arm measurement failed for group $i" }
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/crease_test.py -- "crease$i" "group=${i}:7" crease div=4 require
    if ($LASTEXITCODE) { throw "Check the elbow folds in group $i" }
}
```

The [crease test](scripts/crease_test.py) compares triangles around each bend, skipping neighbours that share a vertex. The test looks for a fold that crosses itself in the sampled elbow region. It leaves the fingers and the distant end of the sleeve to the other checks. [Elbows.json](gallery/Elbows.json) explains the reference height and the segments used in the measurements.

### Rounding the long sleeve

The [comparison](gallery/LongSleeves.png) shows a seated conversation and a guest with a cup. In [sleeve_fit.py](scripts/sleeve_fit.py), `long_sleeve` follows the sleeve of each seated fan. On the coarsest standing figures it also looks at the angle across the whole set of poses. If a turn reaches 0.81 radians, the sleeve gets a closer fit for every pose. The outside takes a smooth curve. The inside folds on a shorter radius. The original shoulder and cuff hold their positions.

On the 12-row sleeves, Blender inserts four extra rows around the joint, preserving split UVs on both sides of a seam. The arms on seated fans with 22 rows already have room for the curve. In the scene, look for the custom property **Soft long sleeves** on a fan to see which arms were fitted. The properties **Sleeve bend.R** and **Sleeve bend.L** record the first added vertex and the number of added vertices. The crease test above includes the extra rows.

### From the docks to the music

[Ensemble](scripts/ensemble.py) applies the motion and fitting passes in order. Change the source and rebuild from the workshop to keep the fittings aligned. The versions in the Blender file already contain their animation keys and modifiers.

| Try this in the timeline | Controls |
|---|---|
| Watch the pair outside the restaurants around frames 895 and 911. Select the empty named `Glance  \|  860`. In the Graph Editor, follow the rotation and location curves through three strides. | [Boardwalk](scripts/boardwalk.py) controls the length and delay of each arm swing and sets the direction and timing of six turns. The Hook uses the vertex group `Eyeline and throat`. Leave the location and rotation keys together to keep the turn about the neck. |
| In the courtyard, select Fan 218, then Fan 535. Follow one person through a release and recovery. Compare the opposite hand with the person beside them. | [Response](scripts/response.py) sets the leading hand, the difference in timing between hands and the weight transfer. The allowances in `ROOM` make space for the nearest neighbours. |
| Start at frame 2689. Follow the bend, then the pick as the camera pulls back to include both hands. | [Attack](scripts/attack.py) sets the initial framing. [Fretwork](scripts/fretwork.py) coordinates the picking hand, moving strings and fretting fingers. Its solo_angles function sets the two close-up cameras. |

To test the rotating heads, evaluate each face twice, with the glance active and with it disabled. The difference isolates the new turn from the blink, mouth and gait. The report in `work/turns.json` includes deviations from the rotation of the cheeks and the motion measured on the fixed part of the body.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/glance_test.py -- "Performance Master.blend" out=turns div=4 repeat require
```

The second report, `work/turns-repeat.json`, follows the six walkers in local coordinates during their shots. Their steps last 24 to 26 frames. Their upper bodies play through three strides before returning to the start. The report also checks the cuffs of the jeans against the socks.

### How a cheer reaches the ground

Look at the feet of Fan 568 from the side for two seconds. [Heel rise](scripts/heelrise.py) holds the front of the shoe against the plaza while the heel rises. The two pushes have different strengths. Each ankle follows its own shoe and the differences blend out near the knee. The hands keep their positions relative to the shoulders.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/heelrise_test.py -- rises "Performance Master.blend" div=4 require
```

For each of the 52 cheering fans with this motion, `work/rises.json` gives the range of tread heights above the local ground, movement at the tip of the shoe and the travel of the heel. On the jeans, the test also checks whether the knit still enters the shoe.

The [head comparison](gallery/Headroom.png) shows why the shoe test has a companion check. For a gallery spectator such as **Fan 143**, look for the linked head and the hook named **Fitted to head**. The neck boundary and any cap sit at the same bind coordinates in every body shape. The linked head carries the lift in its Delta Location curves. The original Location and quaternion curves give the underlying glance. [headrise.py](scripts/headrise.py) gives both motions the same timing as the body.

The check at the neck runs with the detailed fingers and the phone bevel switched on. [surface_index.py](scripts/surface_index.py) maps the original points after the hand and wrist join. It labels the original body with even numbers so a point averaged with a zero on the new hand can still be traced. These labels exist only in the test session.

To measure the moving join, run four groups from the source folder. This samples one cycle per visitor in quarter frames. The four `work/head-track-*.json` files report the maximum separation in millimetres between the 46 edge vertices on each neck and their partners on the linked head. They also report how far the cap, the recut hair and the neck vertices drift from the head control. Try it on the file built locally or substitute a path to the packed Blender file.

```powershell
foreach ($group in 0..3) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/headrise.py -- "Performance Master.blend" $group
    if ($LASTEXITCODE -ne 0) { throw "Head check failed in group $group" }
}
```

To inspect a seam, select the head and its parent together, enter Local View and scrub a full period. Look at the back of the neck as the heels settle. Frame 17 gives a useful comparison for Fan 143. The cast deformation check measures the separation between corresponding vertices on both sides of the neck at each film frame of the motion cycle.

### The phone at the entrance

For the [close-ups](gallery/IndependentDrive.png), look for **Fan 891** at frame **1,176**. The blue shirt and orange wristband are just to the left of the admission board. Her left thumb comes across the screen. The other fingers support the back of the phone.

Smoothing the grip took too much volume out of the wrist. In [contact_fit.py](scripts/contact_fit.py), `fit_phone_wrist` treats each pose in the coordinate system of the case. It estimates the tissue lost around the wrist and pads the transition into the palm. At a deep bend, nearby points on the inside follow one another. The pads at the ends of the fingers keep their original positions. The band, handset and elbow motion stay in place. For [long sleeves](gallery/PhoneGrips.png), `covered_wrist` carries the same contour under the cuff.

To check the fit after a rebuild, run these four groups from the source directory. Each group writes one JSON file in `work`.

```powershell
foreach ($part in 1..4) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/phone_review.py -- "Performance Master.blend" "set=$part/4" "out=wrist$part" div=4 require
    if ($LASTEXITCODE -ne 0) { throw "Phone check failed in group $part" }
}
```

The [measurements](gallery/Wrists.json) cover one cycle for each of 127 people, sampled four times per frame. The section at the wrist is an interpolated loop on the same mesh edges in every pose. Its area is compared with the same loop on the open-hand model. Width and depth are approximate spans along the two principal directions of the section, scaled to a common height of 1.78 m.

The test looks for folds around the wrist and intersections with the two box meshes for the case and glass, exposed wristband faces and watch hardware. It checks whether the arm passes into the long sleeve at the opening. A cuff overlap count records that intentional join. The hidden edge of the band, tiny camera fittings and screen artwork are outside this test. The sample interval leaves room for motion between checks.

### Inspect one phone holder

The [index of 127 grips](gallery/Phones.md) lists the fan numbers. The [two-camera example](Examples/Phone_study.py) selects just the requested people. Start from this source directory. The script looks for the camera master under `work` and then the packed project in the parent folder. You can also pass the exact path as one argument, such as `"source=D:/Landing/The Landing After the Game.blend"`.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P Examples/Phone_study.py -- 891 preview
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P Examples/Phone_study.py -- 891 739 loop
```

The first command renders two small views at frame 1,176. The second renders a complete gesture for each fan from two angles. These studio lights illuminate the actual hand meshes. The second camera follows the phone as it moves. The output folders under `work/phone_study` separate previews from larger images. To revisit an existing angle with new settings add `replace`. The `probe` option evaluates the cameras without writing pictures. For an initial check on a different person, replace 891 with a number from the index. Framing around the head and sleeve will vary.

### Stage fasteners in motion

An underarm adjustment pulled three of the singer’s buttons sideways as her jacket folded. [The last fitting](scripts/buttons.py) follows the original stitch on each moving cloth panel. To inspect all five costumes, run the following after building the performance master.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/button_check.py -- buttons subset contacts
```

In `work/buttons.json`, the `quarter_frames` block for each performer counts checks of the fastener against the actual cloth. It tests whether the post passes through the fabric, measures its depth and records how far it shifts across the surface. The 117,888 measurements include the 29,472 whole-frame samples. The check covers these attachment points only.

### The microphone in the singer’s hand

Frame 2,873 gives a good view of the grip. Isolate **Live • Vocal** and **Band | wireless handheld** in the film scene. Looking straight down the microphone with a clipping region just below the grille reveals how the thumb approaches the index finger. [Compare the two grips](gallery/Grip.png).

The fit happens in [opposition.py](scripts/opposition.py) during the final camera build. Nine landmarks align each right-hand pose with the microphone. The thumb rotates from its base. The surface of the pad rounds over the shaft, and the index finger closes from the far side. The wrist keeps its existing motion. The arm material reads a point attribute called **Concert / nail beds**, which stays with the skin as the fingers turn. Change the **Garnet** shader in that material to try a different polish.

To repeat the measurement on the completed camera master, start in the source directory. The test appends just the singer, microphone and their parents into a temporary session. It does not write to the Blender project.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/mic_check.py -- "Performance Master.blend" step=1 require
```

The columns of `work/mic_contact.json` follow the labels printed at the end of the check. The test takes four samples per frame for the eight-second cycle. It checks the evaluated mesh for finger crossings, measures the distance from the thumb tip to the index surface, and checks pad contact with the actual prop. The grille and the flared steel collar below it have separate distance and intersection checks. Slight compression against the handle is intentional. The radius estimates in millimetres describe the tapered stem. Use the triangle contacts for the switches and collars.

## Editing the fingers and clothing

In the release, **Finish / fingers.R** and **Finish / fingers.L** turn the simpler motion controls into the detailed hand surfaces. Select a waving fan and try adjusting **Turn** or **Phase** in one of these modifiers. The gesture meshes are shared inputs. Make a single-user copy before reshaping a gesture for one character. The geometry node group seats the wrist in the sleeve or welds the short cuff to the arm. The measurements on the working file use the control surface unless the test turns the detail on. Both surfaces are in the file. The renderer and the published viewports show the finished hands.

The fans clapping, holding objects and playing instruments have other controls. [contact_fit.py](scripts/contact_fit.py) shapes the contact surfaces in each keyed pose. The phone case moves with the original hand. A small shader uses a still from a rehearsal render of this scene for the screen. [viewfinder.py](scripts/viewfinder.py) sets the glass, case and camera controls. 

To check the finished hands after building the master, run this in the source folder. It loads the detailed surfaces into an empty Blender session. For a shorter spot check use `steps=8`. Use `group=1:4` through `group=4:4` to split the work across four runs, with a different `out` name per run.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/hand_audit.py -- steps=0 div=1 initial out=hands
```

The check follows each hand through its own motion cycle. It tests contact against the wearer's body and the other hand, counting the first and worst frame of a contact. It excludes the sleeve opening and accessories on the same wrist. The `initial` option checks the finger triangles against each other in the starting pose. For that check throughout the cycle use `cross`.

[The sleeve fit](scripts/sleeve_fit.py) measures the cuff in a plane perpendicular to the arm. [The leg fit](scripts/leg_fit.py) shapes the thighs above the knees, accounting for how much each knee bends. To change a trouser leg directly, use the clothing selection groups on an individual pose. To repeat a change across the cast, edit the fit functions and rebuild the camera master.

### Checking bent legs

Use this after the camera build. Allow a few minutes to read all 1,121 figures. Add a few fan numbers such as `350 613 1096` for a shorter check. The number `0` includes the band. When checking changed proportions, omit `require` to record the result without comparing it against the thresholds used on this version.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/thigh_check.py -- out=thighs require
```

[thigh_check.py](scripts/thigh_check.py) measures the clothing around each thigh from the top of the leg towards the knee. It applies the armature at each keyed pose and scales the distances to a common height of 1.78 m. At each row of vertices it computes the mean distance from the centre of the row. If that number gets larger after a narrowing, it records the largest increase so far. The test ignores the two top rows shared with the hip. It measures the visible leg separately for skirts.

Open `work/thighs.json` to see the result. The five values of `swell_mm` are the minimum, median, 95th percentile, 99th percentile and maximum across the pose samples. The shorts have three extra measurements at the opening, in millimetres. They give the depth of the overlap, the sideways margin inside the cuff and the clearance where skin meets the plane of the hem. The [comparison](gallery/Thighs.json) includes the earlier cut. For the shape of the silhouette and folds, see [the side views](gallery/MotionFit.png). The test measures keyed poses and leaves interpolation and camera assessment to the other checks.

### The fabric at the hip

On Fan 425 the front of the right pocket reached the jersey at frame 45. [See a section through both layers](gallery/Pocket.png). The fitting in [leg_fit.py](scripts/leg_fit.py) uses the side of the leg, a row, a column and an inward allowance in millimetres. It blends over the neighbouring points on the shorts. All the keys of the jersey keep their original positions.

Here is a second check after fitting the standing and seated poses. The first command revisits the tightest part of the bend on this fan. The loop tests all 1,116 people. Both commands use the triangles on the posed surface, including the diagonals Blender picks while a quad changes shape. The regular drape test keeps one triangulation for comparison and measures the centre seam.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/drape_test.py -- pocket "scene=Performance Master.blend" evaluated div=16 require 425
foreach ($group in 1..6) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/drape_test.py -- "surface-$group" "scene=Performance Master.blend" evaluated div=4 "group=$($group):6" require
    if ($LASTEXITCODE -ne 0) { throw "Inspect pocket group $group" }
}
```

### Straps on the two stage coats

[Overcoat](scripts/overcoat.py) adjusts the leather, binding, stitching and buckle over the finished shoulders. The jacket with lapels needs room for a fold and the end of a button. The other jacket carries more of the weight on the outer seam. The two ends remain fitted to each instrument. [The stage costume check](scripts/jacket_test.py) tests each moving strap against the whole coat, the layers over it and the arms.

For an isolated check at eight samples per frame, use [strap_check.py](scripts/strap_check.py). It saves one report per player. The input comes from the camera build.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/strap_check.py -- guitar 'Performance Master.blend' strap-guitar require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/strap_check.py -- bass 'Performance Master.blend' strap-bass require
```

### Watching the thigh through the whole cycle

[The playback check](scripts/thigh_motion.py) reads the posed mesh in Blender, including the space between keys. It can run in eight smaller groups. Run it after building the camera master.

```powershell
foreach ($group in 1..8) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/thigh_motion.py -- "group=${group}:8" div=4
    if ($LASTEXITCODE -ne 0) { throw "Leg playback check failed in group $group" }
}
```

Each file in `work/thigh-motion-1.json` through `work/thigh-motion-8.json` records both sides of every figure in the group. Each pair of values gives a measurement and a frame number. The first frame repeats at the end to include the transition across the loop. `radius_mm` measures widening in mean radius after a narrowing. `diameter_mm` follows the longest line between opposite points on each ring. The two tests respond differently to a crease. `max_mm_per_frame` measures the change in mean radius over time. For shorts, `opening_mm` also reports three clearances. The hair and finger detail switches are off during this check. They do not affect the legs.

The climb at the entrance has separate keyframes. Use the `entrance` option to include all five walkers before, during and after the climb. Use `encore` for the five players at the end of the film, including the drummer’s pedal movements.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/thigh_motion.py -- part=entrance div=4 out=climb
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/thigh_motion.py -- part=encore div=4 out=encore
```

In these two files, the frame numbers refer to the film timeline. Use `first` and `last` for the sample window. `cycle` is the figure’s normal performance period.

### The tops of the sleeves

The arms of a few people looked convincing in profile but the shoulder came to a point when seen from in front. [The shoulder fit](scripts/round_yoke.py) takes the edge of the armhole and the lower sleeve as fixed points. It fits the cloth between them when the top of the sleeve rises too far. It also preserves the centre of each ring, so the correction cannot move the shoulder joint or change the reach of a hand. The script works on both sides of all figures wearing short or long sleeves. On the simpler sleeves, a second smoothing pass can pull across the underarm. That pass runs only on the denser cuts. On the riverwalk, the clothing on a walker repeats with the stride. A glance over a shoulder can take three strides.

The audit checks the triangular cloth panels on the fitted shoulders and the edges called out by the mesh scan. It follows each through the arm motion in quarter frames. To run that part separately after the camera build, use these commands from the source folder.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 "work/Performance Master.blend" -P scripts/meshcheck.py -- geometry
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/sleeve_edges.py -- div=4 require
```

The first command writes `work/geometry.json`. A long edge on a moving seam can be harmless, so the report separates leg edges for the skeleton check and the other edges for the cloth review. The second writes `work/sleeve-edges.json`. Look at `first` for a sample time and triangle pair if a fold crosses the surface. This is a local test. For the arm against clothing, use the separate full cast test above.

### Inside a short sleeve

[The hem](scripts/inside_turn.py) returns along the outermost section of the sleeve. The two inner rows follow the cuff as the arm moves. Where a simple ring of skin ends inside the shirt, the edge of that ring stays behind the folded fabric. This leaves the outer seam and the elbow unchanged. The band members wear single-layer sleeves or jackets.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/hem_check.py -- div=4 require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/armhole_test.py -- div=4 require
```

The first checks the two folded rows against themselves and the outside of each sleeve. It skips adjacent triangles that share vertices and the polygon that closes the interior. The second measures the depth and side clearance of the skin beneath the opening. Look in `work/hems.json` and `work/underlap.json` for the results.

The [matched views of Fan 246](gallery/InsideTheSleeve.png) show the same raised sleeve at frame 40. The small mark on the earlier shirt came from the end of the arm. To inspect the changes, open [inside_turn.py](scripts/inside_turn.py) and find the fan in `sites`. Each list identifies the points near a measured contact. The `ease` value is in millimetres at a reference height of 1.78 m. It moves the fabric under the arm. Zero means the folded edge alone was enough.

Run both checks on the rebuilt cast. The first follows the 65 adjusted fans through their individual loops. The second rechecks three pairs that once brushed each other. The output lists the sample nearest each neighbour and a lower bound for the space between them. The search samples 16 times per frame and stops when both people repeat together or when the film ends.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/sleeve_review.py -- underarm-check 1 underarm div=16
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/crowd_bounds.py -- "Performance Master.blend" gestures require
```

Read `work/underarm-check.json` and `work/gesture-space.json`. A contact marked `Sealed` is the intentional join inside a sleeve. For the second check, inspect the six small offsets in [railspace.py](scripts/railspace.py). The [full crowd search](scripts/crowd_pairs.py) also includes people moving past the group.

### Check the backs of the heads

The [hair comparison](gallery/HairContinuity.png) uses studio lighting to expose the boundary between two layers. On the bassist and the singer, [stage_hair.py](scripts/stage_hair.py) follows the curve of the scalp, draws a tapered bundle along each path and lays finer strands around it. The lower ends have motion keys for the movement of the head and shoulders. [gallery_hair.py](scripts/gallery_hair.py) fits the lower detail hair to the same person’s crown and carries a single hair material across the join. These passes run in the camera build. They leave the rigs and animation timing in place.

The [short cuts](gallery/ShortCuts.png) use the same number of vertices as the earlier guide strips. In [gallery_hair.py](scripts/gallery_hair.py), `short_crop` casts rays from inside each person’s scalp. `short_surface` builds a continuous patch with one boundary. The **At the temples** color attribute blends that person’s skin and hair colors at the edge. The **Short hair  |  Clipper fade** material follows the UV directions across each cut. Fans 026 and 968 use the same hook as their moving heads. Fan 995 carries the hair in the shape keys. Select **Select | Hair** in Edit Mode to inspect the surface.

For an inspection in Blender, select **Live • Bass** or **Live • Vocal**. Look above the ears, then watch the shoulder from behind. The **Select | Hair** group marks the base geometry. The final shape also uses the **Finish / soften locks** modifier. Compare both settings with the same camera. The [stage test](scripts/stage_clearance.py) checks all five players and writes the frames of any triangle overlaps it finds. To isolate the faces, the [skin test](scripts/face_check.py) compares the actual assignments against the original facial chart, allowing for the shared heads and the interior of the mouth.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 "work/Performance Master.blend" -P scripts/face_check.py -- out=skin require
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/stage_clearance.py -- stage-base 1 subset "scene=Performance Master.blend" div=4 jewellery raw
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/stage_clearance.py -- stage-smooth 1 subset "scene=Performance Master.blend" div=4 jewellery
```

The wardrobe command samples each crowd member’s loop at quarter frames. The stage tests above finish that command. The [result file](gallery/Hair.json) records what was measured. See the [process notes](gallery/Process.md#a-closer-look-at-the-hair) for comparisons before and after the different fittings.

### The moving shoulder strap

For the dancer in [the upper row](gallery/AtTheShoulder.png), try frame 24 on Fan 183. Watch the buckle as she leans forward. Fan 180 at frame 39.75 shows the opposite end of the problem. Lifting an arm brings the sleeve close to the outside edge of the strap. The [bag fitting](scripts/shoulder_bag.py) runs with [the lean](scripts/response.py) on all 13 people with both parts. It turns each section around the centre of its attachment and leaves the case rigid. The buckle and stitching follow the same turn. The [webbing test](scripts/webbing_test.py) checks the moving components against the shirt, trousers, cuffs, arms, fingers and trim. The wardrobe command runs that check at half frames. For the finer pass in [Hair.json](gallery/Hair.json), use four divisions per frame. The hair test covers the other side of the strap under the dancer’s hair.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/webbing_test.py -- all-bags "scene=Performance Master.blend" div=4 require
```

Inspect the list in `work/all-bags.json`. Expect 70 entries. Check that each `hits` dictionary is empty. Each sample count should be four times the period of the wearer.

### Reproduce the high step

[The steps at Independent Drive](gallery/Climb.png) give the walkers a deeper bend than the regular stride. [step_fit.py](scripts/step_fit.py) varies how much of the moving thigh and pelvis each row of the pocket follows. The motion at the knee and shoe stays in place. To see the difference, compare Fan 977 at frame 1047.75 with the same person on a level stride. Use the `entrance` playback command above to measure the actual climb. The [playback data](gallery/ThighMotion.json) also includes the band through the end of the film.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/inside_leg.py -- steps "scene=Performance Master.blend" require 975 976 977 978 979
```

This checks the centre seams on all five moving figures, including the climb and a separate level stride. A triangle can share its edge with an adjacent panel. The check skips these neighbours. The main wardrobe command repeats the test across 20 figures with rigged trouser legs.

### Every visitor in profile

Open the [numbered sheets](gallery/Crowd.md) or search the [frame list](gallery/Crowd.csv) for a name. The [wardrobe survey](scripts/muster.py) measures the width and depth of the lower shirt, then looks for the highest local rise above the line from hem to middle. It repeats this around the garment. If the largest rise is 0.01 mm or less at a reference height of 1.78 m, the profile shows the widest flare at the hem instead. For the second picture the survey finds the maximum straight distance from the top of the sleeve to the hand on either side, as a fraction of the wearer’s height.

To [render the two views](scripts/lineup.py) of each person in Blender and [index the results](scripts/rollcall.py), use the following commands after building the performance master.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/muster.py -- out=wardrobe
if ($LASTEXITCODE -ne 0) { throw 'Measurement pass failed' }
foreach ($page in 1..14) {
    & $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/lineup.py -- $page
    if ($LASTEXITCODE -ne 0) { throw "Check page $page" }
}
& $py scripts/rollcall.py
```

The individual plates and pose records stay in `work/lineup`. The final command replaces the numbered sheets, their index and the CSV under `gallery` in the working copy. The CSV’s frame numbers belong to the movement cycle. A placement, a chair or a camera can obscure an individual in the film even when their posture is clear on the sheet.

### Both hands on each instrument

At frame 2689 the guitarist strikes E5 on the high string. Scrub forward five frames and look at the ring finger. It bends the note towards F sharp with two other fingers behind it. The adjacent string moves as the pads reach it. At 2701 the middle finger plays the tenth fret. In the separate study below, compare 2794 with 2803 on the bass. The left little finger plays the same low A twice. The right hand changes from index to middle. The thumb stays on the pickup.

In the film itself, rig 16 pulls back from the guitar neck. Rig 17 starts at the bass pickups on frame 2761. The drummer appears at 2797, on a snare hit. [The camera keys](scripts/fretwork.py) change between the shutters for frames 2796 and 2797. Keep the extra keys on the Dolly, Aim and Lens tracks together when moving this cut. [The finishing script](scripts/conform.py) also skips temporal filtering across that boundary. To change focus without changing the framing, move the Focus empty relative to Aim.

The [cue sheet](gallery/Notes.csv) lists the nearest frame for each of the 67 lead and 70 bass attacks in the final 14 bars. Frames start at 1. Time in seconds starts at 0. A positive audio offset puts the onset after the frame time. String 1 is the highest. Pitch names give the note before a bend. The bass uses B E A D from low to high. The tuning and fingering are choices for this scene.

- Select `Live • Guitar` or `Live • Bass`. The upper arm, forearm and hand bones carry the large movement. The first modifier, **Performance / fingerwork**, applies the finer offsets before the Armature modifier. The player mesh has a **Fretwork point** attribute. A negative index leaves a point alone.
- Search the Outliner for **Phrasing**. Each player has one hidden control mesh. These points store displacements in metres. Their order is significant. Changing the vertex order or applying a modifier that renumbers the points breaks the correspondence.
- Select the control mesh and look under Data Properties for the absolute shape keys. Each key name gives a film frame and fingering. There is also a key between each pair of frames. For small changes, edit a copy and inspect the adjacent keys. For a new phrase, change [the cue lists and hand fitting](scripts/fretwork.py) before rebuilding. The film and photograph scenes share the same performance.
- Each **playing strings** mesh belongs to its instrument. The string keys and both hand controllers repeat every 672 frames. The 14 bars line up with the lead and bass lines in the score from frame 2401 through 3072. Earlier views can repeat this movement over a different part of the arrangement.

After building the model, sample each attack once or test all four hands at quarter frames. The second command includes an intersection test on the moving string meshes.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/string_test.py -- testnotes label=attacks
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/string_test.py -- div=4 label=hands require
```

Compare the results in `work/string-tests` with [Playing.json](gallery/Playing.json). The finger and pick gaps are signed estimates in millimetres against a circular wire. The mesh has ten faces around its circumference. Tiny differences between the two measurements are possible. The wrist angle measures the bend between a fitted palm axis and the forearm. It does not measure rotation around the forearm. These checks cannot catch every possible contact between samples.

### Six cameras for the hand study

[Playing.py](Examples/Playing.py) appends only the two players and instruments to a blank studio. [Playing_video.py](Examples/Playing_video.py) puts the views together and marks the notes. For a small test, run both commands from the source directory. The first skips the rest of the venue. The second makes two 960 × 540 layouts in `work/playing/test`.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -t 3 -P Examples/Playing.py -- label=test scale=0.5 spp=5 f=2691,2794
& $py Examples/Playing_video.py test preview 2691 2794
```

To use the packed project instead, add a quoted argument to the first command, such as `"scene=C:\Landing\The Landing After the Game.blend"`. A relative path is interpreted from the source tree’s `work` directory. The scene check uses the same option. Leave Blender’s startup scene empty of other projects.

The full study uses the original WAV in the local or parent `renders` folder. Run the sound step first if you have only the repository. The two commands below make 240 pairs of views and a ten-second MP4 with stereo audio in `work/playing/concert`. The first two and last two seconds show both instruments. The middle six seconds alternate between the guitar and the bass. The soundtrack starts 110 seconds into the score.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -t 3 -P Examples/Playing.py -- label=concert spp=10 resume
& $py Examples/Playing_video.py concert
```

If you change the rig or the lighting, use a new label. Resume skips existing renders of the correct dimensions. The encoder checks frame count and audio alignment. It leaves an existing MP4 in place.

### Pedalboards and light mounts

At frame 2929 the camera starts pulling back to reveal the whole band. Look below the bass player at the left edge. In the Outliner search for **controls and patch bay** to select a pedalboard. In Edit Mode deselect all vertices and use a vertex group to select a pedal, a length of cable or the rails. The two boards use the same mesh. Use **Object → Relations → Make Single User → Object & Data** first if you want to change just one. The case bottom, pilot lights and switch cores are on the parent instrument, so include those parts if you move a whole board.

[The stage script](scripts/deck.py) also fits the tripod feet, routes the cables and sets the lamp mounts. [Edition](scripts/edition.py) runs that step when packing the portable project. [Negative](scripts/negative.py) does the same in memory for new renders. The performance master on disk keeps the earlier stage hardware. To inspect it, open that master directly or add `earlier_hardware` after `--` when invoking `negative.py` directly on the performance master. This option skips the fitting step. A packed project already contains the new parts.

The finished film has the new hardware on rigs 8–11, 13–15 and 19. The remaining shots, the first four photographs and the earlier portraits use the previous hardware. The differences are easiest to see in [these two versions of frame 2929](gallery/Footswitch.jpg). All views here are interpretations of the stage.

To check the saved project after **pack**, run these commands in the source directory. If you are using the supplied project in its original folder, set `$book` to `"..\The Landing After the Game.blend"` instead.

```powershell
$book = "The Landing After the Game.blend"
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/pedal_check.py -- $book static
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/pedal_check.py -- $book quarter
```

The [check](scripts/pedal_check.py) reads a small portion of the saved scene. It measures the four corners under each board and the three feet on each stand, then checks where the leads meet the plugs. Use `motion` in place of `quarter` for a faster pass at whole frames. The longer run tests both players’ lower legs and boots against the cases, cables and tripods at 96 samples per second. It prints [the measured results](gallery/Floor.json) as a line starting with `PEDAL_REPORT`. These are sampled surface intersections. The script does not simulate the weight of a cable or the force of a foot on a switch.

### The snare stroke

To see why a side view matters, compare the [earlier grip and the final one](gallery/Rebound.png). Frame 2797 is the strike. Step forward to 2801 for the rebound. In the Film scene, rig 17 shows both sticks over the toms. To see the hands in profile, select **Live • Drums**, **Band | drumstick snare** and **Band | drumstick hi-hat** and use Local View.

The [rebound function](scripts/fretwork.py) turns each hand around its stick. It fits the elbow to that grip while retaining a constant upper arm and forearm length at each key. The arm channels use the same linear interpolation as the sticks. In the two **Finish / grip** modifiers, Contact depth controls the pressure against the wood.

From the source directory, sample the four-second performance every quarter frame after the build.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/sound_test.py -- "Performance Master.blend" drums div=4 rebound label=drums.json
```

The [test](scripts/sound_test.py) appends the drummer and kit in memory. It measures contact with the thumb and index finger, intersections between nonadjacent triangles of each arm and hand, and the bend between fitted axes through the forearm and palm. At each strike it measures the tip against the playing surface. Compare `work/drums.json` with `equipment.stage.drums` in [the motion report](gallery/movement.json).

### The two views from the stage

The [bass player](gallery/LowNotes.jpg) and the [two musicians](gallery/BothSides.jpg) show how the hair looks under the actual concert lights. These are supplementary studies. To reproduce them, run the [stage cameras](scripts/wings.py) on the performance master after the camera build. They use the same moving figures and light cues as frames 2669 and 2762 of the film. The camera changes stay in memory. Running this script leaves the film and the set of 18 tripods on disk as they were.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec "work/Performance Master.blend" --python-exit-code 1 -P scripts/wings.py
& $py scripts/wings.py print
```

Each image is 3840 × 2160, with a maximum of 206 samples per pixel. Look in `work/wings/prints` for the finished 16-bit PNGs and `work/wings/prints/Share` for the JPEGs. For a 960 × 540 check, add `-- small` to the Blender command. It writes to `work/wings-small`, and you can skip the print command. Use `-- cpu` for CPU rendering.

## Finding a mesh

[Meshes.csv](gallery/Meshes.csv) gives the Blender data name, one collection and example object to find it by, direct placement count, original geometry and number of shape keys. A zero in **Direct placements** marks a hand template accessed through Geometry Nodes. To edit a single copy of a shared mesh, first use **Object → Relations → Make Single User → Object & Data** on the selected object.

From the source directory, with the editable project one level above it, run the following in PowerShell. The inventory goes to `work/packed.json` and `work/packed-meshes.csv`. The active scene supplies the frame 1804 evaluation. The inventory of all meshes includes data outside its scene collections.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 "../The Landing After the Game.blend" -P scripts/census.py -- packed
```
