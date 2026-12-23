"""Offline entry points for The Landing After the Game. Python 3.11+.

Run from a clean copy of the source kit. Blender jobs always start in
background mode with factory settings. The CLI never installs software,
alters another project or uploads files.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
SCRIPTS = BASE / "scripts"
STUDIO = "The Landing After the Game"
BOOK = STUDIO + ".blend"
WORKSHOP = "work/Workshop.blend"
NEGATIVE = "work/Performance Master.blend"
MUSIC = "renders/Northbank, After Dark.wav"
FANS = "Cast/Two Fans.blend"
TABLE = "Study/The Landing - Table model.blend"
STEPS = {
    "doctor": "Check packages, Blender and the local source assets",
    "sound": "Perform the score, record the room and mix the 128-second stereo track",
    "table": "Build and validate the small rotating architectural model",
    "orbit": "Render the 24-second architectural model loop and check playback",
    "model": "Build the city and bind the 19 moving and 18 still cameras",
    "preview": "Render 960 x 540 film frames into work/preview",
    "photos": "Render and grade the four main photographs, or selected numbers",
    "album": "Render and grade the complete photo series",
    "covers": "Typeset and render the three editable title cards for sharing",
    "pack": "Make the editable two-scene Blender edition",
    "audit": "Test motion, geometry, circulation, footing and sightlines",
    "neighbours": "Check selected pairs of fans along the camera route for surface intersections",
    "sleeves": "Check both arms against sleeves and shirts across the entire crowd",
    "wardrobe": "Check animated hems, trousers, hair, sleeves, watches and bags",
    "performance": "Check hand and foot contact, stage props, articulation and boot tops",
    "cast": "Build the walking pair, export both performers and reimport the files",
    "study": "Film the two fans on their moving belts and print the 16-second study",
    "expose": "Render native UHD frames, resuming from existing complete images",
    "finish": "Grade and encode the two 4K cuts and 1080p companion",
    "check": "Open and test the packed edition in a new Blender process",
    "screen": "Check images, timebases, chapters and audio in the three movies",
}
def launch(*command, blender=False, env=None):
    cmd = list(map(str, command))
    print("  " + subprocess.list2cmdline(cmd), flush=True)
    if args.dry_run:
        return
    settings = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    if blender:
        for key in ("PYTHONHOME", "PYTHONPATH"):
            settings.pop(key, None)
    if env:
        settings.update(env)
    subprocess.run(cmd, cwd=BASE, check=True, env=settings)

def existing(*files):
    if args.dry_run:
        return
    for name in files:
        if not (BASE / name).is_file():
            raise SystemExit(f"Missing {name}. Check the build order in BUILD.md.")

def protect(*files):
    if args.dry_run or args.replace:
        return
    for name in files:
        if (BASE / name).exists():
            raise SystemExit(f"Found {name}. Use a fresh source folder or --replace after backing up edits.")

def python(script, *params, env=None):
    launch(sys.executable, SCRIPTS / (script + ".py"), *params, env=env)

def get_blender():
    exe = args.blender or os.environ.get("BLENDER") or shutil.which("blender")
    if not exe:
        for path in (r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
                     "/Applications/Blender.app/Contents/MacOS/Blender"):
            if Path(path).is_file():
                exe = path
                break
    if not exe:
        if args.dry_run:
            return "blender"
        raise SystemExit("Pass --blender followed by the path to your Blender executable.")
    return str(Path(shutil.which(exe) or exe).resolve())

def build(script, *options, file=None):
    call = [get_blender(), "-b", "--factory-startup", "--python-exit-code", "1"]
    if file:
        existing(file)
        call.append(file)
    if args.threads:
        call.extend(["-t", str(args.threads)])
    call.extend(["-P", SCRIPTS / (script + ".py")])
    if options:
        call.extend(["--", *options])
    launch(*call, blender=True)

def doctor():
    print(sys.version)
    if sys.version_info < (3, 11) or not __debug__:
        raise SystemExit("Use Python 3.11 or newer without -O.")
    if not args.dry_run:
        from importlib import import_module
        for item in ("numpy", "PIL", "scipy", "soundfile", "cv2", "imageio_ffmpeg"):
            m = import_module(item)
            print(item, m.__version__)
        print(f"Free disk space {shutil.disk_usage(BASE).free / 1e9:.1f} GB")
        launch(m.get_ffmpeg_exe(), "-hide_banner", "-version")
    launch(get_blender(), "--version", blender=True)
    python("audit_assets")

def sound():
    protect(MUSIC)
    python("northbank", "--name", "take2")
    python("console", "--name", "take2")
    python("place", "voices", "foley")
    python("soundstage", "--save")

def table():
    protect(TABLE)
    build("landing", "tabletop", *(["replace"] if args.replace else []))
    build("table_check", "check", "proof", file=TABLE)

def orbit():
    existing(TABLE)
    protect("renders/The Landing - Table model.mp4")
    build("table_check", "orbit", *(["replace"] if args.replace else []), file=TABLE)
    python("table_print", *replace)

def model():
    if not args.dry_run and (BASE / "work/reel/negative.txt").exists():
        raise SystemExit("Use a fresh source folder. The local master has a render record.")
    protect(WORKSHOP, NEGATIVE)
    build("landing")
    build("camera_master", Path(NEGATIVE).name, file=WORKSHOP)

def preview():
    frames = sorted(set(args.frames or [109, 428, 1176, 1804, 2448, 2968]))
    build("negative", "@preview", "small", "instances", "distant", "visibility",
          "samples=6", *frames, file=NEGATIVE)

def photos():
    if args.step == "photos" and not args.numbers:
        items = [1, 2, 3, 4]
    else:
        items = sorted(set(args.numbers or range(1, 19)))
    for ns, selection in [(224, [n for n in items if n < 5]), (192, [n for n in items if n >= 5])]:
        if selection:
            build("negative", "@photosRaw", "plates", "sixteen", "best", "instances",
                  f"samples={ns}", *(["overwrite"] if args.replace else []), *selection, file=NEGATIVE)
    python("grade", *replace, *items)

def covers():
    file="Publishing/Title cards.blend"
    protect(file, "Publishing/Covers/01_Balcony.png", "Publishing/Covers/02_Roof.png", "Publishing/Covers/03_River.png",
            "Publishing/Covers/01_Balcony.jpg", "Publishing/Covers/02_Roof.jpg", "Publishing/Covers/03_River.jpg")
    existing(*["renders/Photographs/Share/"+name+".jpg" for name in
               ("01_Southbank", "03_The_Balcony", "04_The_Landing_From_Above")])
    build("jackets", "build")
    build("jackets", "print", "portable", file=file)

def pack():
    protect(BOOK)
    existing(MUSIC)
    if not args.dry_run:
        for i in range(1, 5):
            if not list((BASE / "renders/Photographs/Share").glob(f"{i:02d}_*.jpg")):
                raise SystemExit("Run the photos step before making the packed edition.")
    build("edition", file=NEGATIVE)
    build("verify_edition", "portable", file=BOOK)

def audit():
    build("rigcheck", file=WORKSHOP)
    for test, params in [
        ("meshcheck", ["geometry"]), ("deformcheck", ["cycles"]),
        ("staircheck", []), ("treadcheck", []), ("support", ["contacts"]),
        ("flightcheck", []), ("billboard", []), ("passage", ["route"]),
        ("census", ["census"]), ("sightlines", []),
    ]:
        build(test, *params, file=NEGATIVE)
    build("shoe_cues", Path(NEGATIVE).name)
    python("head_motion")
    build("flexcheck")
    build("thigh_check","out=thighs","require")
    build("face_check", "out=skin", "require", file=NEGATIVE)
    build("sleeve_edges","div=4","require")
    build("hem_check","div=4","require")
    build("promenade")
    build("promenade", "stationary", NEGATIVE, "553", "840")
    build("hardware")
    build("button_check", "buttons", "subset")
    build("waterline")
    build("cafe_test")
    build("cafe_test", Path(NEGATIVE).name, "census-rows", "rim-fit", "rim")
    for i in range(12):
        build("handrail", str(i), Path(NEGATIVE).name, "rail", "require")
    build("inlay_test")
    build("riverfeet")
    build("riverfeet", "Performance Master.blend", "close")
    build("shoulder", "shoulder", "1", "subset", "scene=Performance Master.blend")
    build("sleeve_review", "sleeves", "1", "principals", "fittings")

def neighbours():
    existing(NEGATIVE)
    groups = json.loads((SCRIPTS / "neighbours.json").read_text(encoding="utf-8-sig"))
    pairs = tests = planned = 0
    contact = []
    for i, group in enumerate(groups, 1):
        build("passing", str(i))
        if not args.dry_run:
            name = f"passing-{i:02d}.json"
            result = json.loads((BASE / "work" / name).read_text(encoding="utf-8"))
            assert len(group) == result["pairs"]
            pairs += result["pairs"]
            tests += result["checked"]
            planned += result["planned"]
            if result["contacts"]:
                contact.append(name)
    if args.dry_run:
        return
    print("Checked", tests, "of", planned, "scheduled samples for", pairs, "pairs.")
    if contact:
        print("Review overlaps in", ", ".join(contact))
    else:
        print("No mesh intersections in the sampled pairs and poses.")

def sleeves():
    existing(NEGATIVE)
    # Read small groups to keep peak memory lower than loading the full city.
    periods = []
    for i in range(1, 16):
        name = f"crowd-{i:02d}"
        build("sleeve_review", name, "1", "supporting", "fittings", "div=4", f"group={i}:15")
        if not args.dry_run:
            records = BASE / "work" / f"{name}.json"
            periods.extend(json.loads(records.read_text(encoding="utf-8")))
    build("sleeve_review", "sleeves", "1", "principals", "fittings", "div=4")
    if args.dry_run:
        return
    featured = json.loads((BASE / "work" / "sleeves.json").read_text(encoding="utf-8"))
    assert all(r["frames"] == r["period"]*4 for r in periods + featured)
    assert len(periods) == 1076 and len(featured) == 45
    assert len({r["name"] for r in periods + featured}) == 1121
    assert not any(not k.endswith(" vs Sealed") for r in periods + featured for k in r["count"])
    print("Checked", len(periods + featured), "people in", sum(r["frames"] for r in periods + featured), "poses")

def wardrobe():
    existing(NEGATIVE)
    scene = "scene=" + Path(NEGATIVE).name
    counts = {}
    for script, prefix, extra in [
        ("drape_test", "drape", ["folds"]),
        ("trouser_test", "denim", ["div=4","contacts"]),
        ("bracelet_test", "bands", ["div=2"]),
        ("webbing_test", "satchels", ["div=2"]),
    ]:
        rows = []
        for i in range(1, 25):
            out = f"{prefix}-{i:02d}"
            build(script, out, scene, f"group={i}:24", "require", *extra)
            if not args.dry_run:
                path = BASE / "work" / (out + ".json")
                rows.extend(json.loads(path.read_text(encoding="utf-8")))
        if args.dry_run:
            continue
        assert len({r["seed"] for r in rows}) == len(rows)
        if prefix == "drape":
            assert len(rows) == 1116 and all(r["frames"] == r["period"] for r in rows)
            assert not any(r["contacts"] or r["flips"] for r in rows)
            counts[prefix] = sum(r["frames"] for r in rows)
        elif prefix == "denim":
            assert len(rows)==643
            assert all(r["fitted"] and r["frames"]*6 == r["tests"] and r["knit"]["contact_tests"]==r["frames"]*2 for r in rows)
            assert all(not r["conflicts"] and not r["knit"]["misses"] and r["peak"]["rearward_mm"][0]<0. for r in rows)
            counts[prefix] = sum(r["frames"] for r in rows)
        elif prefix == "satchels":
            assert len(rows) == 70 and all(r["samples"] == r["period"] * 2 for r in rows)
            assert not any(r["hits"] for r in rows)
            counts[prefix] = sum(r["samples"] for r in rows)
        else:
            assert all(r["samples"] == r["period"] * 2 for r in rows if r["bands"])
            parts = [b for r in rows for b in r["bands"]]
            assert len(parts) == 651 and sum(b["style"] == "watch" for b in parts) == 92
            assert not any(b["skin"] or b["glass"] or b["detached"] or b["crystal"] for b in parts)
            assert not any(r["crossings"] for r in rows)
            assert max(b["max_gap"][0] for b in parts) <= 1.25
            counts[prefix] = sum(len(r["bands"]) * r["samples"] for r in rows)
    build("drape_test", "drive", scene, "div=4", "stairs", "folds", "require", "975", "976", "977", "978", "979")
    if not args.dry_run:
        drive=json.loads((BASE / "work" / "drive.json").read_text(encoding="utf-8"))
        assert len(drive)==5 and sum(r["frames"] for r in drive)==1946
        assert all(not r["contacts"] and not r["flips"] and r["seam_peak_mm"]<.01 for r in drive)
        counts["entrance steps"] = sum(r["frames"] for r in drive)
    near = [866, 867, 870, 991, 992, 613, 614, 975, 615, 976, 616, 977, 617, 978, 618, 979, 980, 860, 981, 861, 864]
    rows = []
    for part in range(4):
        batch = near[part*6:(part+1)*6]
        name = f"drape-motion-{part+1:02d}"
        build("drape_test", name, scene, "div=4", "folds", "require", *map(str,batch))
        if not args.dry_run:
            path = BASE / "work" / (name + ".json")
            rows.extend(json.loads(path.read_text(encoding="utf-8")))
    build("inside_leg", "inseams", scene, "require", *map(str,near))
    if not args.dry_run:
        inner = json.loads((BASE / "work" / "inseams.json").read_text(encoding="utf-8"))
        assert len(inner)==20 and not any(r["hits"] for r in inner)
        counts["inside leg"] = sum(r["frames"] for r in inner)
        assert counts["inside leg"] == 6177
        assert len(rows) == len(near) == len({r["seed"] for r in rows})
        assert all(r["period"] * 4 == r["frames"] and not r["contacts"] and not r["flips"] for r in rows)
        seams = [r for r in rows if r["seam_peak_mm"] is not None]
        assert len(seams) == 20 and max(r["seam_peak_mm"] for r in seams) < .01
        counts["seam"] = sum(r["frames"] for r in seams)
    cases={}
    for i in range(1,9):
        key=f"locks-{i:02d}"
        build("locks",key,"1",scene,f"group={i}:8","div=4","require")
        if not args.dry_run:
            cases.update(json.loads((BASE / "work" / (key+".json")).read_text(encoding="utf-8")))
    build("locks","locks-fitted","1",scene,"fitted","div=4","require")
    for mode in (["raw"], []):
        group = "stage-base" if mode else "stage-smooth"
        build("stage_clearance", group, "1", "subset", scene, "div=4", "jewellery", *mode)
    if not args.dry_run:
        assert set(map(int,cases))==set(range(6,1122))
        assert all(not x["hits"] and 4*x["period"]==x["samples"] for x in cases.values())
        counts["hair and clothes"]=sum(x["samples"] for x in cases.values())
        fine=json.loads((BASE / "work" / "locks-fitted.json").read_text(encoding="utf-8"))
        assert all(not x["hits"] and x["samples"]==4*x["period"] for x in fine.values())
        assert fine
        counts["hair details"]=sum(x["samples"] for x in fine.values())
        print("Completed sample counts",counts)

def performance():
    existing(NEGATIVE)
    scene = "scene=" + NEGATIVE
    for role, div in [("vocal", 4), ("keys", 12), ("drums", 4)]:
        build("sound_test", Path(NEGATIVE).name, role, f"div={div}", f"label=performance-{role}.json")
    for script, div in [("soundboard_test", 2), ("riser_test", 4), ("welt_test", 2), ("vowel_test", 4)]:
        build(script, scene, f"div={div}", "require", f"label={script}.json")

def cast():
    protect(FANS, "Cast/Florida Walk.glb", "Cast/Georgia Walk.glb")
    build("duet")
    build("duet_check", "print", "portable", file=FANS)
    build("trouser_test", "studio-legs", "div=4", "contacts", "require", file=FANS)
    build("portrait_test", "portrait", "div=4", "require", file=FANS)
    for seed, name in [(7801, "Georgia"), (308, "Florida")]:
        build("exchange", seed, file=FANS)
        build("return_walk", name)
        python("walk_reader", name)

def study():
    existing(FANS, "work/audio/direct.wav")
    protect("Cast/Two Fans - Motion study.mp4")
    build("portraitfilm", "coverage", file=FANS)
    build("portraitfilm", "final", "--width", "3840", "--samples", "30", *(["--gpu"] if args.gpu else []), *replace, file=FANS)
    python("duet_print", *replace)

def expose():
    existing(NEGATIVE)
    only = ["--shots", *sorted(set(args.shots))] if args.shots else []
    python("shoot", "--blend", NEGATIVE, "--batch", 44, *only, env={"BLENDER": get_blender()})

def finish():
    existing(MUSIC)
    if not args.dry_run:
        from scripts.shoot import complete, photo, plans
        for shot in plans():
            for k in range(shot["start"], shot["end"] + 1):
                path = photo(BASE / "work/reel", k)
                if not complete(path, True):
                    raise SystemExit(f"Run expose to finish frame {k}.")
    python("conform", "--deep", *replace)
    # The uninterrupted walk reuses shot 14 exactly, fading only its two outside shots.
    python("conform", 13, 15, "--deep", "--span", 2041, 2688, "--walk", "--name", "walk", *replace)
    for options in [[], ["--walk"], ["--phone"]]:
        python("premiere", *options, *replace)
    python("render_report")

def dispatch():
    if args.shots and args.step != "expose":
        raise SystemExit("--shots is for expose.")
    if args.frames and args.step != "preview":
        raise SystemExit("--frames is for preview.")
    if args.numbers and args.step not in ("photos", "album"):
        raise SystemExit("--numbers is for photos and album.")
    jobs = dict(doctor=doctor, model=model, table=table, orbit=orbit, sound=sound, preview=preview, photos=photos,
                album=photos, covers=covers, pack=pack, audit=audit, sleeves=sleeves, neighbours=neighbours,
                wardrobe=wardrobe, performance=performance, cast=cast, study=study, expose=expose, finish=finish,
                check=lambda: build("verify_edition", "portable", file=BOOK),
                screen=lambda: python("inspection", "movie", "walk", "phone"))
    if not args.dry_run and not __debug__:
        raise SystemExit("The quality checks require assertions. Run without -O.")
    jobs[args.step]()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter,
        epilog="\n".join(f"  {name:10s}{help_}" for name, help_ in STEPS.items()))
    parser.add_argument("step", choices=list(STEPS), metavar="STEP")
    parser.add_argument("--blender", help="Blender executable. Also reads the BLENDER environment variable.")
    parser.add_argument("--threads", type=int, default=0, metavar="N", help="Worker threads for Blender jobs such as the CPU motion study. Film rendering uses its own settings.")
    parser.add_argument("--gpu", action="store_true", help="Use a supported NVIDIA OptiX device for the 4K studio study.")
    parser.add_argument("--dry-run", action="store_true", help="Print the commands without running them.")
    parser.add_argument("--replace", action="store_true", help="Regenerate the chosen outputs, preserving the raw film frames.")
    parser.add_argument("--frames", type=int, nargs="+", metavar="F", help="Preview specific frames from 1 through 3072.")
    parser.add_argument("--numbers", type=int, nargs="+", metavar="N", help="Photograph numbers from 1 through 18.")
    parser.add_argument("--shots", type=int, nargs="+", metavar="N", help="Film shot numbers from 1 through 19.")
    args = parser.parse_args()
    if args.threads < 0:
        parser.error("--threads must be zero or positive.")
    for field, high in (("numbers", 18), ("frames", 3072), ("shots", 19)):
        if any(item < 1 or item > high for item in getattr(args, field) or []):
            parser.error(f"--{field} accepts values from 1 through {high}.")
    replace = ["--replace"] if args.replace else []
    dispatch()
