# Two poses for every visitor

To check the crowd, I took the textures off and gave each part of the body a different colour. The **orange** surface is the shirt or outer layer. **Blue** marks the lower body. The light areas show the arms and fingers. The grey head includes the hair and, where present, a hat. Each cell uses the evaluated geometry at one frame. I turned the figure around its belt and used the same scale in all three directions to fit it in the cell. The pictures show proportion and pose. Use the [photographs](README.md) to judge the lighting, faces and fabric.

Choose a sheet to open it at full size. Each label gives the fan number and Blender frame. For example, to check the dancer with the shoulder bag, find **183** on sheet 3. To look at the strap during the lean, see the [separate comparison](AtTheShoulder.png). The [frame list](Crowd.csv) lets you search by fan number, garment or action. Search the Blender Outliner for the number, including leading zeros on fans 006 to 099.

The [measurements](../scripts/muster.py) cover one motion cycle per person. The side view shows the largest outward rise in the lower shirt. For a straight cut I used the frame where the shirt flared out most at the hem. The second view shows the longer of the two reaches from the top of a sleeve to the farthest point of that hand. The views can select the same frame. They use whole frames from each person’s cycle, independent of when the person enters the film.

The five players have a [separate fitting](Process.md#reaching-the-band). Their numbers precede the crowd. People who sit appear without the chairs or tables. Walkers can appear mid-stride, with the ground removed. See the [movement checks](movement.json) for shoes and railings.

| Sheet and fan numbers | Lower shirt in profile | Fingers at full reach |
|:---|:---|:---|
| **01** · 006–085 | [![Profile for 6 to 85](Profile01.webp)](Profile01.webp) | [![Reach for 6 to 85](Reach01.webp)](Reach01.webp) |
| **02** · 086–165 | [![Profile for 86 to 165](Profile02.webp)](Profile02.webp) | [![Reach for 86 to 165](Reach02.webp)](Reach02.webp) |
| **03** · 166–245 | [![Profile for 166 to 245](Profile03.webp)](Profile03.webp) | [![Reach for 166 to 245](Reach03.webp)](Reach03.webp) |
| **04** · 246–325 | [![Profile for 246 to 325](Profile04.webp)](Profile04.webp) | [![Reach for 246 to 325](Reach04.webp)](Reach04.webp) |
| **05** · 326–405 | [![Profile for 326 to 405](Profile05.webp)](Profile05.webp) | [![Reach for 326 to 405](Reach05.webp)](Reach05.webp) |
| **06** · 406–485 | [![Profile for 406 to 485](Profile06.webp)](Profile06.webp) | [![Reach for 406 to 485](Reach06.webp)](Reach06.webp) |
| **07** · 486–565 | [![Profile for 486 to 565](Profile07.webp)](Profile07.webp) | [![Reach for 486 to 565](Reach07.webp)](Reach07.webp) |
| **08** · 566–645 | [![Profile for 566 to 645](Profile08.webp)](Profile08.webp) | [![Reach for 566 to 645](Reach08.webp)](Reach08.webp) |
| **09** · 646–725 | [![Profile for 646 to 725](Profile09.webp)](Profile09.webp) | [![Reach for 646 to 725](Reach09.webp)](Reach09.webp) |
| **10** · 726–805 | [![Profile for 726 to 805](Profile10.webp)](Profile10.webp) | [![Reach for 726 to 805](Reach10.webp)](Reach10.webp) |
| **11** · 806–885 | [![Profile for 806 to 885](Profile11.webp)](Profile11.webp) | [![Reach for 806 to 885](Reach11.webp)](Reach11.webp) |
| **12** · 886–965 | [![Profile for 886 to 965](Profile12.webp)](Profile12.webp) | [![Reach for 886 to 965](Reach12.webp)](Reach12.webp) |
| **13** · 966–1045 | [![Profile for 966 to 1045](Profile13.webp)](Profile13.webp) | [![Reach for 966 to 1045](Reach13.webp)](Reach13.webp) |
| **14** · 1046–1121 | [![Profile for 1046 to 1121](Profile14.webp)](Profile14.webp) | [![Reach for 1046 to 1121](Reach14.webp)](Reach14.webp) |

[Reproduce these views](../BUILD.md#every-visitor-in-profile) · [Back to the fitting notes](Process.md)
