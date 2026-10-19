from pathlib import Path
import math
import pypdfium2 as pdfium
from PIL import Image, ImageDraw

pdf = pdfium.PdfDocument("tmp_final_qa/report.pdf")
out = Path("tmp_final_qa/pages")
out.mkdir(parents=True, exist_ok=True)
thumbs = []
for i, page in enumerate(pdf):
    bitmap = page.render(scale=1.5)
    image = bitmap.to_pil().convert("RGB")
    path = out / f"page-{i+1}.png"
    image.save(path)
    thumb = image.copy()
    thumb.thumbnail((510, 660))
    canvas = Image.new("RGB", (530, 700), "white")
    canvas.paste(thumb, ((530-thumb.width)//2, 25))
    ImageDraw.Draw(canvas).text((12, 8), f"Page {i+1}", fill="black")
    thumbs.append(canvas)

for sheet_idx in range(math.ceil(len(thumbs) / 4)):
    sheet = Image.new("RGB", (1060, 1400), "#d9d9d9")
    for j, thumb in enumerate(thumbs[sheet_idx*4:(sheet_idx+1)*4]):
        x = (j % 2) * 530
        y = (j // 2) * 700
        sheet.paste(thumb, (x, y))
    sheet.save(Path("tmp_final_qa") / f"contact-{sheet_idx+1}.png")
print(f"pages={len(pdf)} contacts={math.ceil(len(thumbs)/4)}")
