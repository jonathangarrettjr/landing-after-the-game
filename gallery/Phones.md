# Phones in the crowd

[![Four camera angles on eight grips, including the fan on Independent Drive](Grips14.webp)](Grips14.webp)

In the [entrance photograph](02_Independent_Drive.jpg), look just left of the $10 sign. The fan in blue holds a phone in her left hand. The wrist between the orange band and the heel of the palm looked too narrow. The [first set of close-ups](IndependentDrive.png) shows the change at frame **1,176**.

I used that observation to check **all 127 phone holders**. At four instants per frame, I measured the area of a cross section through the wrist. For each person I chose the smallest area in a complete cycle and rendered that pose from four angles in Blender. On [sheet 14](Grips14.webp), fan 891 is at frame **25.25** in her repeating gesture. The entrance photograph catches a different moment.

Read each group from left to right. Follow the sleeve around the elbow, look at the turn from the wrist into the palm, then compare the thumb on the screen side with the fingertips on the back. There are 68 left hands and 59 right hands. The 22 long sleeves cover part of the wrist.

## Two views of one gesture

[![A spectator raises her phone while a second camera follows her fingers](PhoneMotion.webp)](PhoneMotion.webp)

On the left, follow the elbow as it straightens. On the right, the camera travels around the **same hand at the same instant**. First comes Fan 891 in her blue shirt, with the orange band on her left wrist. The second fan is 739. Her phone is in her right hand and the orange sleeve covers the base of her wrist.

These are complete gestures from the moving cast. The camera for the close-up moves independently of the spectator. The frame counter refers to Blender time. The study uses its own lighting and hides the other people so the hand stays in view. The preview samples the 24 fps study at roughly 12 fps. Use the [two-camera example](../Examples/Phone_study.py) to inspect another fan from the list.

## Find a fan

The 16 sheets contain 508 close-ups. Choose a sheet to see it at full resolution. Fan numbers follow the names in the Outliner.

| Open | Fan numbers |
|:--|:--|
| [Sheet 01](Grips01.webp) | 15 · 43 · 50 · 51 · 53 · 56 · 62 · 67 |
| [Sheet 02](Grips02.webp) | 70 · 83 · 100 · 108 · 113 · 114 · 128 · 145 |
| [Sheet 03](Grips03.webp) | 151 · 164 · 173 · 179 · 189 · 194 · 215 · 216 |
| [Sheet 04](Grips04.webp) | 217 · 222 · 230 · 234 · 236 · 242 · 245 · 249 |
| [Sheet 05](Grips05.webp) | 258 · 260 · 263 · 266 · 278 · 288 · 290 · 312 |
| [Sheet 06](Grips06.webp) | 313 · 320 · 331 · 341 · 352 · 364 · 378 · 381 |
| [Sheet 07](Grips07.webp) | 386 · 395 · 403 · 409 · 411 · 441 · 444 · 448 |
| [Sheet 08](Grips08.webp) | 451 · 462 · 463 · 464 · 466 · 471 · 473 · 478 |
| [Sheet 09](Grips09.webp) | 487 · 496 · 498 · 499 · 507 · 510 · 523 · 544 |
| [Sheet 10](Grips10.webp) | 547 · 548 · 560 · 569 · 572 · 587 · 595 · 596 |
| [Sheet 11](Grips11.webp) | 597 · 599 · 601 · 604 · 622 · 728 · 735 · 739 |
| [Sheet 12](Grips12.webp) | 741 · 826 · 828 · 832 · 834 · 842 · 843 · 844 |
| [Sheet 13](Grips13.webp) | 847 · 850 · 852 · 854 · 857 · 870 · 876 · 881 |
| [Sheet 14](Grips14.webp) | 888 · **891** · 900 · 903 · 907 · 910 · 938 · 958 |
| [Sheet 15](Grips15.webp) | 959 · 961 · 962 · 967 · 970 · 973 · 974 · 994 |
| [Sheet 16](Grips16.webp) | 995 · 997 · 998 · 1046 · 1054 · 1062 · 1108 |

## Where the fingers meet the case

[![Fan 870’s phone from the back, the edge and an oblique angle](EdgeOn.png)](EdgeOn.png)

Fan 870 had the largest change in the distance between a fingertip and the case. These views show frame 80 of that gesture. Across the loop the four pads ranged from 0.20 mm inside the plane of the case to 0.45 mm outside, rounded to hundredths. His arm uses a skeleton and corrective shapes. The other 126 grips stayed within 0.09 mm of that plane.

The thumb hovers over the screen. I measured the [distances](Fingertips.json) from selected points on the fingers to the flat parts of the back and display. The check excludes the curved edge of the case. It gives an estimate of contact, with no simulation of skin pressure.

To repeat the test on one person, start in the source directory and run the [measurement script](../Examples/Fingertips.py). It reads the rebuilt camera master or the packed project in the parent folder.

```powershell
& $env:BLENDER -b --factory-startup --disable-autoexec --python-exit-code 1 -P Examples/Fingertips.py -- 870 out=detail
```

Open `work/phone_study/detail.json` to see the range for each finger. For the full check, omit the fan number and add `set=1/4`, then repeat with `set=2/4` through `set=4/4`. Give each group its own output name, for example `out=detail2`. The optional `require` switch checks the tolerances used for this model.

## How to read the check

The neutral background and lights are for inspection. The pose, case, fingers and clothing come from the saved project with the final modifiers turned on. The screen shows an illustrative image made for the scene. It does not play back a recording of the concert.

The [measurement file](Wrists.json) lists the cycle length, side, clothing, width range and sample frame by fan number. Its `worst` field identifies the frame on the sheet. The [Blender test](../scripts/phone_review.py) also checks for folds in the skin and crossings with the case, screen and exposed wristwear. These tests cover the mesh at sampled times. They cannot tell us how comfortable a grip would be.

[Back to the fitting notes](Process.md) · [All visitors](Crowd.md) · [How to repeat the measurements](../BUILD.md#the-phone-at-the-entrance)

