from pathlib import Path
import pypdfium2 as pdfium

qa = Path("tmp_monthly_comments/qa")
for month in ("september", "october"):
    pdf = pdfium.PdfDocument(qa / f"{month}.pdf")
    assert len(pdf) == 1, (month, len(pdf))
    image = pdf[0].render(scale=2).to_pil().convert("RGB")
    image.save(qa / f"{month}.png")
    print(month, len(pdf), image.size)
