"""Index the Blender silhouette sheets. Requires Python and Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features
import csv
import json

ROOT = Path(__file__).resolve().parents[1]
HEAD = """# Two poses for every visitor

To check the crowd, I took the textures off and gave each part of the body a different colour. The **orange** surface is the shirt or outer layer. **Blue** marks the lower body. The light areas show the arms and fingers. The grey head includes the hair and, where present, a hat. Each cell uses the evaluated geometry at one frame. I turned the figure around its belt and used the same scale in all three directions to fit it in the cell. The pictures show proportion and pose. Use the [photographs](README.md) to judge the lighting, faces and fabric.

Choose a sheet to open it at full size. Each label gives the fan number and Blender frame. For example, to check the dancer with the shoulder bag, find **183** on sheet 3. To look at the strap during the lean, see the [separate comparison](AtTheShoulder.png). The [frame list](Crowd.csv) lets you search by fan number, garment or action. Search the Blender Outliner for the number, including leading zeros on fans 006 to 099.

The [measurements](../scripts/muster.py) cover one motion cycle per person. The side view shows the largest outward rise in the lower shirt. For a straight cut I used the frame where the shirt flared out most at the hem. The second view shows the longer of the two reaches from the top of a sleeve to the farthest point of that hand. The views can select the same frame. They use whole frames from each person’s cycle, independent of when the person enters the film.

The five players have a [separate fitting](Process.md#reaching-the-band). Their numbers precede the crowd. People who sit appear without the chairs or tables. Walkers can appear mid-stride, with the ground removed. See the [movement checks](movement.json) for shoes and railings.

| Sheet and fan numbers | Lower shirt in profile | Fingers at full reach |
|:---|:---|:---|
"""


def write_page(source, output, rows, group, column):
    picture = Image.open(source)
    assert picture.size == (1600, 1920) and picture.mode == 'RGB'
    pad = 28
    bar = 27
    cw, ch = 160, 240
    canvas = Image.new('RGB', (cw*10+pad*2, 8*(ch+bar)+pad+96), '#101a23')
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=17)
    label = ImageFont.load_default(size=25)
    title = ImageFont.load_default(size=32)
    faint, paper, amber = '#a4bbcc', '#f3e7dc', '#f2ad64'
    caption = ('Lower shirt in profile', 'Longest reach')[column]
    pen.text((pad, 43), caption, font=title, anchor='lm', fill=paper)
    pen.text((canvas.width-pad, 43), f'SHEET {group:02}     /     FAN  +  FRAME',
             font=label, anchor='rm', fill=amber)
    for i, (person, tests) in enumerate(rows.items()):
        line, cell = divmod(i, 10)
        x = cell*cw
        y = line*ch
        left, top = x+pad, 88+line*(ch+bar)
        view = picture.crop((x, y, x+cw, y+ch))
        assert max(c[1] for c in view.getextrema()) > 128, (source, person)
        canvas.paste(view, (left, top))
        point = tests['tests'][column]
        pen.text((left+76, top+ch+12), f'#{int(person):03}', anchor='rm', font=font, fill=paper)
        pen.text((left+84, top+ch+12), f'F{point[1]}', anchor='lm', font=font, fill=faint)
    canvas.save(output, 'WEBP', quality=93, method=5)
    with Image.open(output) as stored:
        stored.load()
        assert stored.size == canvas.size


def publish(source, result, limit=14, records=None):
    if not features.check('webp'):
        raise RuntimeError('Pillow needs WebP support')
    result.mkdir(exist_ok=True, parents=True)
    header = ['fan','object','role','shirt','lower','period_frames','profile_frame',
              'profile_measure','profile_mm_at_1780','reach_frame','hand',
              'reach_as_fraction_of_height','sheet']
    roster = json.loads((records or source.parent/'wardrobe.json').read_text(encoding='utf-8-sig'))
    columns = roster['columns']
    actors = {p['number']:p for p in roster['people']}
    assert set(actors) == set(range(6,1122)) and roster['samples'] == 95480
    table = []
    page = HEAD
    for k in range(1,limit+1):
        prefix = source/f'group_{k:02}'
        specs = json.loads(prefix.with_suffix('.json').read_text(encoding='utf8'))
        lo = 6+80*(k-1)
        hi = min(lo+79, 1121)
        assert list(map(int, specs)) == list(range(lo,hi+1))
        for tag, item in specs.items():
            n = int(tag)
            actor = actors[n]
            waist, reach = item['tests']
            assert int(item['name'].split()[1]) == n
            assert waist[0] in ('ridge','flare') and reach[0] in ('reach.R','reach.L')
            for key, frame, value, angle, scale in (waist,reach):
                ix = columns.index(key)
                assert frame == actor['peak_at'][ix] and value == actor['high'][ix]
                assert 1 <= frame <= actor['period'] and 0 < scale <= 1
            table.append([n,item['name'],actor['role'],actor['top'],actor['bottom'],
                          actor['period'],waist[1],waist[0],round(waist[2],4),reach[1],
                          reach[0][-1],round(reach[2],5),k])
        cell = f'| **{k:02}** · {lo:03}–{hi:03} '
        for i, title in enumerate(('Profile', 'Reach')):
            name = f'{title}{k:02}.webp'
            write_page(source/f'{prefix.name}_{i}.png', result/name, specs, k, i)
            cell += f'| [![{title} for {lo} to {hi}]({name})]({name}) '
        page += cell+'|\n'
        print(k, lo, hi, flush=True)
    if limit == 14:
        assert len(table) == 1116
        page += '\n[Reproduce these views](../BUILD.md#every-visitor-in-profile) · [Back to the fitting notes](Process.md)\n'
        with (result/'Crowd.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            csv.writer(stream).writerows([header]+table)
        (result/'Crowd.md').write_text(page,encoding='utf8')


if __name__ == '__main__':
    publish(ROOT/'work'/'lineup', ROOT/'gallery')
