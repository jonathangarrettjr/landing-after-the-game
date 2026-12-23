# The Landing After the Game

**Jacksonville, Florida · October 27, 2018**  
A two-minute trip back to the Jacksonville Landing, built and animated in Blender.

## Watch the films

- [The Landing After the Game (4K, 2:08)](https://youtu.be/UYgVZb0rens) — the finished recreation.
- [One More Saturday (5:16)](https://youtu.be/GPElHnUpsfw) — the making-of, narrated by Jonathan Garrett Jr.
- [Reusable production prompt](PROMPT.md) — the complete, hindsight-informed brief for trying this on your own place and hardware.
- [Making-of sources and production evidence](MAKING-OF.md) · [English captions](Making-of.en.srt)

This began as a personal nostalgia project: my friends and I attended the Georgia–Florida rivalry weekend for more than fifteen years, and the Landing was where we returned after the game. It also became an experiment in how far ChatGPT 6.3 Astra in Persistent mode could take a local Blender project on an RTX 3080. The full original turn took 133 hours, 37 minutes and 25.557 seconds from start to finish, including rendering and waits. Logged camera render jobs took about 89 hours 47 minutes across retained and superseded passes; the retained final-camera batch took about 41 hours 15 minutes. The handoff occupied approximately 694 GB on disk (936.28 GB in logical file lengths). These are measured project totals, not a universal hardware requirement, active coding time, or a quota/cost estimate. The making-of explains why later refinements extended the run, and why I recommend a clear scope lock and a stopping point.

The place and event are historically researched; the scene, fictional crowd and band, lighting, and original score are reconstructions rather than archival footage. No school, venue, band, or tool-provider endorsement is implied.

[![Looking down from the upper gallery at the crowd, the red stage canopy and the blue bridge.](gallery/03_The_Balcony.jpg)](gallery/03_The_Balcony.jpg)

On Georgia–Florida Saturday, you could hear the band before you could see it. Come in off Independent Drive, go up the escalators and find a spot at the rail. When the camera comes back downstairs, follow the blue number 51 and the red number 5 through the courtyard to the stage.

[Photographs](gallery/README.md) · [Camera paths](gallery/Route.png) · [Historical sources and video log](Sources.md) · [How to build it](BUILD.md) · [Credits](CREDITS.md)

## A night in 128 seconds

| Time | In the film |
|:---|:---|
| 0:00 | Across the St. Johns, the Main Street Bridge and its reflection |
| 0:14 | Above the roofs, then down to the docks and flags |
| 0:35 | East along the Riverwalk, then around to the entrance on Independent Drive |
| 0:52 | Through the doors, up the escalators and along the upper gallery |
| 1:11 | The balcony, fountain court and both sets of fans |
| 1:25 | A continuous walk through the crowd |
| 1:46 | The last approach to the stage and a closer look at the band |

The full film is **The Landing After the Game - 4K.mp4**. The companion **Follow the Music** takes the uninterrupted 27-second move from 1:25 to 1:52 and gives it its own beginning and ending. A separate 16-second 4K motion study follows the two supporters in a lighting studio.

[![Camera tracks across the river and through the Landing.](gallery/Route.png)](gallery/Route.png)

[This drawing](scripts/map_tour.py) follows the actual camera locations at each of the 3,072 frames. The move from Independent Drive covers 72.7 metres. The move past the fountain covers 55.9 metres.

This repository contains the build scripts, their inputs, preview images and measurements. The large Blender and movie files are separate. With the full package, open **The Landing After the Game.blend** in Blender 5.3.1. It opens in the upstairs camera at frame 1804. Use the **Proofs** workspace to see four finished stills, or press F12 to render a new view. The **Notes** workspace contains the shooting guide and historical references.

[![Downtown seen from across the St. Johns River with the blue bridge on the right.](gallery/01_Southbank.jpg)](gallery/01_Southbank.jpg)

## A small model with a moving roof

The [table model](Examples/The%20Landing%20-%20Table%20model.blend) is a 22 MiB introduction to the building. Open the downloaded file in Blender 5.3.1 and press Space. The camera circles once in 24 seconds. At frame 506, the two concentric roofs rise above the hall. Try hiding the roof assembly in the Outliner or selecting an individual roof sheet to see how an array gives the building its curve.

[![Orbit of the architectural model showing the moving roof.](gallery/Tabletop.webp)](Examples/The%20Landing%20-%20Table%20model.blend)

[Assembled](gallery/Assembled.png) · [With the roof raised](gallery/Lift.png)

The building comes from the same [Blender modules](scripts/landing.py) used for the night scene. [The display code](scripts/tabletop.py) gives it a scale of 1 to 250, four brass lifting pins and a strip of blue water. The mechanism was made for this model. The full-size building had a fixed roof.

## Building the place

On the left edge of the opening shot, the blue glass roof belongs to One Enterprise Center. The [Water Street model](scripts/water_street.py) uses the 2017 aerial to separate the Times-Union Center, the hotel, the office tower and the angled CSX building farther west. The 16a collection keeps the roof signs editable and the window lights separate from the repeated office floors.

[Three sets of Blender studies](gallery/Process.md) show the first blocks, the first lighting tests and the finished photographs.

Early aerials and courtyard photographs showed how the two roof levels wrapped around the fountain. The later evidence changed the model. The 2017 city aerial helped place the river edge, entrances and neighboring blocks. Photographs from August to November 2018 helped with the storefronts and interior. A 2017 video shows the Southbank through the stage, which helped establish which way the musicians faced.

| Street side | River side |
|---|---|
| [![The game-night entrance from Independent Drive](gallery/02_Independent_Drive.jpg)](gallery/02_Independent_Drive.jpg) | [![The paired orange roofs and fan-shaped court from above](gallery/04_The_Landing_From_Above.jpg)](gallery/04_The_Landing_From_Above.jpg) |

The venue scheduled Bay Kings Band on the Sleiman Riverfront Stage from 8:30 p.m. to 1:30 a.m. That tells us where and when a show was planned. The five fictional performers, instruments, light cues and music in this film are an imagined concert. No footage of that specific set was verified. The [evidence log](Sources.md) separates the documented layout from the reconstruction.

Follow the glass tower down to the street in this [paired elevation and roof plan](gallery/Northbank.png). The fountain is the origin of the model. The orange roofs sit between Independent Drive and the river. Both drawings come from the scene geometry, with people and most planting omitted so the building lines are visible.

[![South elevation and roof plan from the CSX headquarters to the Main Street Bridge](gallery/Northbank.png)](gallery/Northbank.png)

### Two corrections in the first shot

The first bridge looked unfinished at the far end. A closer look at the steelwork showed why. The upper members curve into sloping end posts. Transverse bracing joins the two sides over the roadway.

[![Earlier and revised views of the north end of the Main Street Bridge at frame 82.](gallery/Bridge.png)](gallery/Bridge.png)

Across the water the lettering on the eastern gable ran together. Checking it against dated pictures turned up a more important issue. The Sushi Koja diamond was still on the building in August 2018, years after the restaurant closed. The new version carries it into October and leaves room around the sign.

[![Earlier and revised versions of the east facade with the Sushi Koja diamond restored.](gallery/Pavilion.png)](gallery/Pavilion.png)

I [checked the encoded opening](scripts/opening.py) against the camera path. On each of the 172 full-brightness frames, the test follows the near sloping member from the upper truss to the deck. It also measures the dark space between the two lines of lettering on each gable. See [the results](gallery/opening.json) for the limits of each check.

### Flags and foot traffic

The five flags share a breeze. The hoists stay pinned while smaller folds travel at different rates toward each free edge. A light passing through the fabric picks out the stars from both sides. The river shot also revealed two people speeding up at the wrong point. Removing a stray keyframe from an earlier preview fixed both paths. I checked every frame of six walks along the quay. Their horizontal speeds stay between 0.97 and 1.05 m/s, rounded. At 130 other spots on the waterfront, people sit, talk, drink, watch, check phones or lean on the rail. The dock lines move with the boats at one end and stay fixed at the pier at the other.

[![Four seconds of the early flag motion above the revised wind.](gallery/Wind.webp)](gallery/Wind.webp)

These are the same 96 frames of the camera move, cropped to follow the flags. The upper half comes from the earlier test. The lower half shows the finished cloth. The preview shows every second frame at 12 fps.

## Making a crowd you can walk through

The [viewing log](Sources.md) has the details I watched for. In one recording from game weekend, a fan brings one hand down while the other hangs in the air. That changed how I timed [the audience](scripts/response.py). In another clip a guitarist at the Landing picks with very little motion at the elbow. I animated [the pick against the strings](scripts/fretwork.py) and worked back up the arm. On the promenade I gave six walkers [a longer look across the path](scripts/boardwalk.py).

One person at the table led to a much larger change. The elbow was in the right place, but there was another corner halfway up the arm. I lined up the fabric at the shoulder, the cuff and the skin inside it. See the [two views of Fan 1027](gallery/Straight.png). In that arm the largest estimated offset from the shoulder-to-elbow line fell from 55.0 to 1.7 mm at a reference height of 1.78 m. I checked both arms of every person, including the band. The [report](gallery/Elbows.json) explains what the measurements can tell you. The [per-arm list](gallery/Elbows.csv) gives the frame to look at for each reading.

A later close-up caught a new crease on the inside of a seated fan’s elbow. Fitting the sleeve had changed the width of his upper arm. I [reshaped the bend](gallery/ElbowArc.png) and added 29,952 vertices across 681 arms on 488 people. The camera, lighting and pose in each comparison are identical.

The point on a red jersey was a different problem. The outside of the elbow needed more fabric to turn the corner. I [fitted the long sleeves](gallery/LongSleeves.png) across 100 fans. The cuffs stay put, so the same hands still hold the cups and phones.

I checked 2,242 arms across 777,280 positions. I also [followed the shoes](scripts/heelrise_test.py) of 52 fans through 10,076 cheering poses. They rise on their toes and let their heels settle between beats. These tests cover the sampled surfaces and times. People in the distance have simpler geometry, and the occasional fold or overlap is possible.

There are 1,116 spectators and five musicians. The scene gives a group at the railing different actions from a group on the dance floor. The people closest to the walk glance sideways, adjust their stride on the steps and move their hands. The musicians have separate instruments, hand poses and animated controls.

| Two supporters in the studio | At the stage |
|---|---|
| [![Two supporters on moving belts](gallery/Walking.jpg)](gallery/Walking.jpg) | [![Original band performing on the riverfront](gallery/BothSides.jpg)](gallery/BothSides.jpg) |

The heads and limbs start with MakeHuman Community data. Seven sheets of fictional faces made with OpenAI image generation contribute color to the 3D skin. Modeling and animation control the eyes, jaws, fingers, hair and fabric. [Reference sheets and prompts](assets/portraits/Portrait%20prompts.md) explain the surface work.

A few things only became obvious during close-up tests. The bill of number 5’s cap now shares vertices with the crown. The gold studs on number 51 follow points on both moving earlobes. A close view of the shoes revealed a glimpse of daylight between a sneaker and a moving trouser leg. The final model includes a knitted section inside each pair of jeans.

I also [measured the shape of each head](scripts/head_motion.py). The ratio between crown-to-chin distance and cheek width can change as someone opens their mouth. Using the same 3D landmarks throughout a cycle separates that movement from the angle of the camera. The largest range among the 1,116 fans and staff was 1.64% of the individual’s median ratio. For the singer it was 3.26%.

[![Left and right earlobe details on the Florida supporter](gallery/Ears.png)](gallery/Ears.png)

The singer’s eyes lost their highlights when she turned away from the overheads. I added a low, broad fill from the front of the stage. A second surface map lets the lips and eyelids catch more light than the rest of the face. Here’s the same expression in an isolated lighting test. The microphone, scenery and other performers are hidden.

[![Two lighting tests of the lead singer, with the scene lights held in position and a soft return added at the front of the stage.](gallery/Stage.png)](gallery/Stage.png)

When the singer bent forward, three buttons moved sideways with respect to the fold in her jacket. I attached them to the moving seam and [checked the posts against the fabric](BUILD.md#stage-fasteners-in-motion). The check covered all 76 fasteners on stage at four instants per frame.

For the guitar close-up, the player’s hand and the neck have separate controls. Corrective shapes place the fingers along the strings. A finger lifts from one note as the next moves into place. The geometry check runs the fingers past the solid neck over a full loop. The camera focuses on the strings. Further back on the stage, each drumstick follows the drummer’s grip and the cymbal contact.

The piano keys gave me a way to check how much the hands were doing. I followed the fingertips down, adjusted the key surfaces and set the release on each note. Twelve of the 24 keys in the playing area now move. At the drum kit, the kick pedal and the soundtrack read the same [chart](scripts/downbeats.py). The drummer repeats a four-second upper-body movement, while the right foot follows the variations over the full 128 seconds.

| The player’s reach | The drummer’s boot and pedal |
|---|---|
| [![Checking the fingers against the keys](gallery/Keyboard.png)](gallery/Keyboard.png) | [![The boot and the kick pedal](gallery/Pedal.png)](gallery/Pedal.png) |

After the trouser fitting, a sliver of light showed between the player and the drum stool. [A view from the side](gallery/DrumSeat.png) helped me set the cushion height without moving his feet. The [hardware test](scripts/riser_test.py) covers the final 16 seconds at four samples per frame.

A hand resting at the hip was a harder problem than a raised arm. It cleared the sleeve, then disappeared into a skirt for two frames. The new fit measures the space beside the moving leg at finger height. The wrist, palm and any drink move together.

[![The same two people in the original and revised fits.](gallery/Sleeves.png)](gallery/Sleeves.png)

The jerseys looked plausible one at a time. In a crowd, the repeated bulge along the bottom of each shirt caught the eye. I used the shape of the trousers or skirt underneath each one to cut the lower panels. Small diagonal folds start at the seams. The new fit meant I also had to [re-route some crossbody straps](gallery/Crossbody.png) and look at the join between the legs from several angles. A moving watch has to clear its wearer’s hand and the bands beside it. The watch case, strap and crystal have [their own tests](scripts/bracelet_test.py).

[![Fitting the lower edge of each jersey, same figures in the same poses](gallery/Hems.png)](gallery/Hems.png)

In one dance step the pocket of a pair of shorts came through a white jersey. This [section through the hip](gallery/Pocket.png) shows the small change that lets the hem hang free. I sampled the lower shirt panels and the clothing underneath at four points per frame for all 1,116 visitors.

I checked the lower edges of the shirts in 95,480 poses. The test follows the silhouette from the hem toward the ribs. A raised patch of fabric shows up as a local peak. Scaled to a person 1.78 m tall, the largest peak was 6.2 mm among people on their feet and 6.7 mm on a [seated guest](gallery/Supper.png). These are measurements of the cut. They helped me decide [which profiles to look at](gallery/Profiles.png).

When a fan reaches up, the shoulder rolls forward and a little cloth lifts on that side. I gave 213 cheering or dancing fans an [elbow and shoulder motion](scripts/applause.py) that preserves each person’s upper arm and forearm lengths. Another 127 hold up phones. I followed the hands and phones through the gesture. The easiest place to spot the difference is from [behind the crowd](gallery/Skyward.png).

I followed both arms in [190,752 samples](gallery/Overhead.json) across the cheering, dancing and phone gestures. The longest reach among the cheering group fell from 46.4% to 43.0% of the character’s height, measured from high on the sleeve to the farthest point of the hand. The [front and rear views](gallery/Reach.png) give the fan and frame numbers so you can see the same poses in the file.

The [applause comparison](gallery/Applause.png) shows what happened when I changed the gestures of 39 clapping fans. The palms start from the same target and the elbows follow. On the smaller figures I [reshaped the fingers and joined the wrists](gallery/Waves.png). The [fitting notes](BUILD.md#final-fittings) explain how to check a pose in Blender.

The next fitting started with a comment about the jeans just above the ankles. The denim bunched up enough to catch the other leg as it swung through. I [recut the lower panels](scripts/trouser.py) from the calf down and moved the wear marks to the side seams. At the widest point of the fold, the Georgia fan’s jeans flared by 25.6 mm in the first study and 2.0 mm in the revised one. The [side views](gallery/Stride.png) show what that meant in a stride.

The [three steps at Independent Drive](gallery/Ascent.png) gave me a better test than walking on level ground. At the top of a step one thigh poked through a blue shirt. I spread the bend over more of the fabric and checked the front and back at the same instant. You can edit the weights on the five walkers or select their Smooth modifier to see how it affects the seam.

[![Front of the jeans on both walkers before and after tailoring](gallery/LowerLeg.png)](gallery/LowerLeg.png)

The [clothing test](scripts/sleeve_review.py) compares bare arms and hands against shirts on all 1,121 people. Four samples of each of 97,160 cycle frames give 388,640 checks. At 24 fps the samples are just over ten milliseconds apart. For the 1,116 spectators and staff it also checks wrists, trousers, skirts, layers and shoulder bags. The test allows contact at the opening where an arm comes out of its sleeve. I also checked the hems on 21 rigged fans at quarter-frame intervals, a total of 5,036 poses. The [stage fastener test](scripts/button_check.py) covers 76 buttons and studs. The [hair check](scripts/shoulder.py) follows the bassist and vocalist through 864 poses.

The blue-shirted fan beside the admission sign led to a [closer look at the phone grips](gallery/IndependentDrive.png). Smoothing the hand around the case had narrowed the wrist just above the orange band. I restored the contour on all 127 phone holders and checked [53,840 points in their motion](gallery/Wrists.json), including the moments between frames. The [visual index](gallery/Phones.md) shows each person at the moment of smallest measured wrist area, from four angles. The [second set of views](gallery/PhoneGrips.png) shows the extra contour carried under the cuffs.

One spectator's wrist bent back sharply to keep a paper cup upright. Moving her elbow let her raise the cup while the fingers kept their grip. At the back of her neck, the hood now follows nine points on the lower edge of the collar. See [the same pose from behind](gallery/CollarSeam.png), [two more haircuts](gallery/Forelocks.png) and [the shoulder seams](gallery/Armholes.png).

[![The Florida supporter's grip and folded hood before and after the fitting](gallery/AToast.png)](gallery/Process.md#a-toast)

The next problem appeared at a café table. A seated visitor could clear a shirt and still put a hand through a plate. I adjusted the seated pose for 36 diners, gave their feet space beside the pedestal and checked the movement beside the dishes. A second pass with the finished outfits found four bags catching on table edges. The [smaller tops](scripts/inlay.py) keep a narrow metal rim and leave room for the plates and bags. I [checked all 36 diners](scripts/cafe_test.py) against the furniture and table settings in 14,636 poses, including three samples between each pair of frames.

One guest’s right sleeve stretched as she leaned into a conversation. From the side, I could also see daylight behind her buttons. I [spread the bend over three panels](gallery/Stitching.png) and refitted all 55 polos. When I followed the 165 buttons through 53,100 sampled positions, every button touched both the shirt and the strip underneath it.

A fan reaching over the balcony can clear a neighbor and still clip an upright. I changed the [standing positions](scripts/railspace.py), moved a Riverwalk chair 49 mm toward the table and [tested the fixtures](scripts/handrail.py) against 323 stationary visitors and six walkers. I also [adjusted the stance](scripts/treads.py) of 21 fans on the stairs. Each shoe moves as a unit, with the change easing out along the leg. The closest edge clearance I measured was just over 7 mm.

At frame 40, look at [Fan 246’s raised arm](gallery/InsideTheSleeve.png). A tiny triangle of skin showed through the orange shirt. I reshaped the hidden end of the arm inside the sleeve and checked for the same problem across the crowd and the band. The check includes contacts hidden under layers of fabric. I adjusted 80 sleeves and underarms across 65 fans, then followed those fans through 86,448 poses at 16 samples per frame.

Hands need room to move past the person next door. One fan reached into a dancer’s hair, two friends touched fingertips, and a hand grazed the fabric of another fan’s shirt. I moved each person less than two centimetres. I then measured the gap over 82,944 paired poses. Even the closest pair had at least 12.5 mm of clearance at the sampled instants. See the [measurements](gallery/movement.json) and [how to check an edit](BUILD.md#inside-a-short-sleeve).

For a few frames during a conversation, the upper arm ended just outside a short sleeve. The [matched views](gallery/Sleeve.png) show the gap and the repair. I adjusted 236 arms on 207 people. A [second test](scripts/armhole_test.py) followed the edge under all 1,814 short sleeves and vest openings in 619,328 samples. The long sleeves have separate checks at the wrist.

On the balcony, a waving hand could clear a light until I switched on the individual fingers. I tightened three strings of lights and then [checked hands and rails](gallery/RailSpace.png) through 129,908 poses on 329 visitors. Eight people needed a little more room for their hands, and I kept one neighbour with them. I changed where they stand so their arms still follow the original gestures.

Across the scene 149 people had small changes in placement. The [pair test](scripts/passing.py) compared 1,463 pairs involving 1,021 visitors. It found no surface intersections in the 207,876 pair and frame combinations sampled. The [review frames](scripts/neighbours.json) are included so another artist can test an edit against the same gestures.

The new cup grips changed the reach of some elbows. I moved three people, two along the curve of the upper rail and one next to a dancer below. I then [checked 15 pairs in every frame](BUILD.md#room-at-the-rail) of the film. Three pairs that had touched were now separated by at least 46 millimetres along the measured axis at the sampled poses.

For the final pass I checked all 622,170 possible pairs of visitors and staff over the course of the film. The [first test](scripts/crowd_bounds.py) uses each person’s moving outline to rule out pairs that have room between them. For the 1,032 remaining cases, I [compared the triangles](scripts/passing.py) at the same instant. I found no intersections between visitors in those checks. The test works on whole frames and excludes the five musicians. The [motion report](gallery/movement.json) also covers the café furniture and the [band’s jacket and strap fitting](gallery/Backstage.png).

[![Two fans at one of the tables in the gallery before and after refitting](gallery/Gallery.png)](gallery/Gallery.png)

In the west promenade test, one shoe moved almost 30 mm while the sole was still near the pavement. The two walkers kept their speed, but their shoes needed a little longer to take their weight. I added [foot placement curves](scripts/plant.py) to those two walkers and another 16 on the way to the stage. Among those 18 walkers, the [test](scripts/riverfeet.py) measured at most 2.87 mm of horizontal movement between frames as a shoe took weight. The same test on the four distant dock paths reached about 17 mm. The five people on the entrance steps have their own timing.

The model is designed for these cameras. Some silhouettes remain stylized. At the back of the crowd, simpler loops and repeated heads save memory. Moves through scenery behind the modeled route can expose unfinished back surfaces. The [motion measurements](gallery/movement.json) describe sampled checks and their limits.

One of the last fixes came from looking over the bassist’s shoulder. The strands stopped high on the head, so the style seemed to change halfway down. I [followed the hair from crown to nape](gallery/HairContinuity.png) and [checked the fit](gallery/Hair.json) through a full cycle for each person. The [stage cameras](scripts/wings.py) let you see both players in the concert lighting.

The [short cuts](gallery/ShortCuts.png) had a different problem. A few guide strips caught the light as sharp, disconnected lines. I redistributed those vertices into one surface per scalp on 337 people. The new surface shares the movement of each head. Open Fan 026 at frame 48 to see how close a hand passes behind him.

[![The bass player, with the keyboard player and the Main Street Bridge behind](gallery/LowNotes.jpg)](gallery/LowNotes.jpg)

[See both players](gallery/BothSides.jpg) · [Reproduce the pictures](BUILD.md#the-two-views-from-the-stage)

## Playing the last fourteen bars

[![The playing hands on the studio cameras with the lead and bass notes below](gallery/Playing.jpg)](gallery/Playing.jpg)

At 1:52 the camera catches a bend on the high E string. To play it, the guitarist curls the ring finger over the twelfth fret and brings the index and middle fingers alongside it. The wrist turns with the hand. Look at the next string as the fingertips approach it.

At 1:55 the camera moves to the bass. The thumb stays on the pickup. The snare brings the drummer into view a second and a half later. To stay with the bass across that cut, look at frames 2794 and 2803 in the separate hand study. The left little finger holds the same position at the tenth fret while the right hand plays the two attacks with different fingers. [Compare the hand study and film at three matching frames.](gallery/ThroughTheCut.jpg)

I used the lead and bass parts of the original score to time [137 notes](gallery/Notes.csv). The string choices and fingerings are my interpretation. The [contact report](gallery/Playing.json) covers 2,688 instants for each of the four hands. The film uses the closing phrase in the approach to the stage. Earlier views in the editable scene can repeat those 14 bars. The source includes [the six camera angles and instructions for the ten-second study](BUILD.md#six-cameras-for-the-hand-study).

At 2:02 the camera moves back to the band. A low view caught a [cable ending just short of the pedalboard](gallery/Process.md#a-lead-on-the-floor). I gave the guitarist and bassist linked boards and followed their boots over the full phrase. [See the same frame before and after](gallery/Footswitch.jpg) or [check the scene in Blender](BUILD.md#pedalboards-and-light-mounts).

## Working on the scene

| I want to change… | Start with… |
|---|---|
| The canopy and the sign over the court | [Roof pitches](scripts/roofs.py) · [Lettering](scripts/fascia.py) · [Modular parts](scripts/components.py) |
| The approach to Independent Drive | [Entrance](scripts/entry2018.py) · [Escalators](scripts/inside.py) · [Camera path](scripts/tour.py) |
| Flags, boats or the steelwork on the right | [Wind and cloth](scripts/riverwind.py) · [Moorings](scripts/berths.py) · [Trusses](scripts/through_truss.py) |
| Fans at the railing and people walking | [Casting](scripts/audience.py) · [Poses](scripts/motion.py) · [Footing](scripts/footing.py) · [Hands and sleeves](scripts/clearance.py) · [Supporting cast](scripts/sidefit.py) · [Spacing](scripts/social.py) |
| The cup and hood | [Right arm](scripts/toast.py) · [Paper cup](scripts/paper_cup.py) · [Hood](scripts/fleece.py) · [Back seam](scripts/neckline_test.py) |
| The guitar close-up | [Scored fingers and strings](scripts/fretwork.py) · [Contact tests](scripts/string_test.py) · [Playing positions](scripts/fingerboard.py) · [Fittings](scripts/luthier.py) · [Performers](scripts/suede.py) · [Jacket stitching](scripts/stagecloth.py) |
| The sound as the camera approaches the band | [Score](scripts/northbank.py) · [Placement](scripts/place.py) · [Mix](scripts/soundstage.py) |

## Inside the .blend

| Measured in the packed file | Count |
|---|---:|
| Objects across the shared sets | 6,701 |
| Distinct meshes in the file, including 28 hand templates | 1,759 |
| Vertices across those meshes, counted once each | 12,777,302 |
| Triangles across those meshes, counted once each | 21,689,608 |
| Vertices after placement and modifiers at frame 1804 | 29,350,452 |
| Triangles after placement and modifiers at frame 1804 | 45,706,460 |
| People with animated shape keys | 1,121 |
| Live armatures / bones | 26 / 390 |
| Array / Bevel / Hook modifiers | 297 / 1,258 / 738 |
| Geometry Nodes modifiers, including 1,452 for hands | 1,465 |
| Film cameras / still cameras | 19 / 18 |

To find a mesh in Blender, look it up in [Meshes.csv](gallery/Meshes.csv) and paste the example object name into the Outliner search field. The 1,731 meshes placed directly in the scene contain 12,730,346 vertices. The placed total includes 9,878 control points for the arms and hands of the guitar and bass players. These points carry animation data. They have no faces and stay hidden in the render. Another 46,956 belong to the 28 hand templates that Geometry Nodes draws on the crowd. These templates have zero direct placements. Select a fan and inspect **Finish / fingers** to change the gesture.

The [scene inventory](gallery/scene.json) separates source geometry, repeated objects and geometry evaluated at one frame. Chairs, columns, palms, rail parts and some portraits share mesh data. One chair mesh appears 399 times. A roof section uses a radial array. Posts and balusters retain their array controls. Some fixed fittings are grouped into larger meshes.

For a smaller editing example, **Two Fans.blend** contains two live skeletons, their clothing and expressions, and a rotating camera. The belts use the original stride. The placement curves for the brick paving stay in the city scene. The two GLB examples retain the joints and animated morphs with simpler materials. After importing them into empty Blender scenes, sampled vertices differed from the Blender originals by less than 0.007 mm across 149 pose comparisons. Viewers can still differ in interpolation and shading.

## Sound and rendering

**Northbank, After Dark** is an original 64-bar instrumental at 120 beats per minute. It combines sampled single notes and drum strikes with synthesized keys. The mix places the stage sound, crowd, water and footsteps along the camera route. The [credits](CREDITS.md) identify the recordings, font licenses and model sources.

This project grew out of a conversation with Codex, inspired by [the Crystal Palace reconstruction](https://github.com/tamoghnakabi-wq/crystal-palace-blender). The work ran through local Blender command-line jobs and Python scripts. Low-resolution tests came first. The final movie used Cycles on one RTX 3080 with 10 GB of VRAM. Each of the 3,072 frames was rendered at 3840 × 2160. The finishing scripts use adjacent frames to reduce noise, then apply color, titles and fades before encoding at 24 fps.

The finished frames took **41 hours and 15 minutes** of logged rendering, including batch startup. The median was 47.7 seconds per frame. Model building, previews, photographs, audio, editing and interrupted attempts are separate. See the [per-shot timings](gallery/timing.csv) and [summary](gallery/timing.json).

Start with the [build guide](BUILD.md). It covers scene generation, a low-resolution preview, the photo series, score, editable projects, movie finishing and quality checks.


## Use and attribution

The repository is public so readers can examine the workflow, build scripts, evidence and reusable production brief. No blanket software or artwork license has been selected. The third-party materials retain their respective licenses; see [CREDITS.md](CREDITS.md). Please do not assume unrestricted reuse of the full film or all original project assets. The full packed scene and share package are separate release assets rather than ordinary Git files.
