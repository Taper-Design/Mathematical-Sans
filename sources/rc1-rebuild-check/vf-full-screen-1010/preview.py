import base64
import html
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parent
path = out / 'MathematicalVariableStudy.ttf'
coverage = json.loads((out/'Coverage.json').read_text())['included']
preferred = ['x⁶ + x⁸ + x⁹', 'a₆ + a₈ + a₉', '₹ 1,000', '«Mathematical Sans»', '12′ 3″', 'a → b', 'α² + β² = r²']
text = '    '.join(line for line in preferred if set(line) <= set(coverage))
text = text or 'Geometry gives form to thought. 0123456789'
text = ''.join(c for c in text if c in coverage)
specimen = "    ".join([line for line in preferred if set(line) <= set(coverage)][:4]) or text
data = base64.b64encode(path.read_bytes()).decode()
(out/'Preview.html').write_text(f'''<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mathematical Sans Variable — symbols and numbers prototype</title>
<style>
@font-face{{font-family:Study;src:url(data:font/ttf;base64,{data}) format("truetype");font-weight:200 700}}
body{{max-width:65rem;margin:4rem auto;padding:0 1.2rem;font:16px system-ui;color:#161616}}
input{{width:min(23rem,70%);vertical-align:middle}} #sample{{font:400 clamp(1.7rem,5.5vw,3.8rem)/1.2 Study, sans-serif;overflow-wrap:anywhere}}
</style>
<h1>Mathematical Sans Variable</h1>
<label>ウェイト <input id="weight" type="range" min="200" max="700" value="400"> <output id="value">400</output></label>
<p id="sample" contenteditable="true" spellcheck="false" aria-label="英文・ギリシャ文字・数式を入力">{html.escape(text)}</p>
<script>
const weight = document.querySelector('#weight');
weight.addEventListener('input', () => {{
 document.querySelector('#value').value = weight.value;
 document.querySelector('#sample').style.fontWeight = weight.value;
}});
</script></html>''', encoding='utf-8')
image = Image.new('RGB', (1150, 584), 'white')
draw = ImageDraw.Draw(image)
label = ImageFont.truetype('DejaVuSans.ttf', 18)
draw.text((32, 23), 'Mathematical Sans Variable / symbols and numbers prototype', font=label, fill='#333')
for i, weight in enumerate((200, 300, 400, 500, 600, 700)):
    y = 74 + 83*i
    font = ImageFont.truetype(str(path), 34)
    font.set_variation_by_axes([weight])
    draw.text((32, y+10), str(weight), font=label, fill='#555')
    while font.getlength(specimen) > 1000:
        font = ImageFont.truetype(str(path), font.size-1)
        font.set_variation_by_axes([weight])
    draw.text((112, y), specimen, font=font, fill='black')
image.save(out/'Weight-Specimen.png')
