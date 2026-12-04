import io
import shutil
from pathlib import Path

import fitz  # pymupdf
import numpy as np
from PIL import Image, ImageFilter

BASE_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = BASE_DIR / "data" / "synthetic_eval"
OUT_ROOT = BASE_DIR / "data" / "synthetic_eval_degraded"

DPI = 100
SEED = 42


def apply_blur(img, radius, rng):
    return img.filter(ImageFilter.GaussianBlur(radius))


def apply_noise(img, sigma, rng):
    gray = np.asarray(img.convert("L"), dtype=np.float32)
    noisy = np.clip(gray + rng.normal(0, sigma, gray.shape), 0, 255)
    return Image.fromarray(noisy.astype(np.uint8)).convert("RGB")


def apply_rotation(img, angle, rng):
    return img.rotate(
        angle,
        expand=True,
        fillcolor=(255, 255, 255),
        resample=Image.Resampling.BICUBIC,
    )


FUNCS = {"blur": apply_blur, "noise": apply_noise, "rotate": apply_rotation}

# condition name -> (kind, strength)
CONDITIONS = {
    "blur_light": ("blur", 1),
    "blur_medium": ("blur", 2),
    "blur_heavy": ("blur", 4),
    "noise_light": ("noise", 25),
    "noise_medium": ("noise", 60),
    "noise_heavy": ("noise", 100),
    "rotate_light": ("rotate", 2),
    "rotate_medium": ("rotate", 5),
    "rotate_heavy": ("rotate", 10),
}


def degrade_pdf(src, dst, kind, strength, rng):
    doc = fitz.open(src)
    pages = []
    for page in doc:
        pix = page.get_pixmap(dpi=DPI)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        pages.append(FUNCS[kind](img, strength, rng))
    doc.close()

    dst.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(
        dst, "PDF", resolution=DPI,
        save_all=True, append_images=pages[1:],
    )


def main():
    pdfs = sorted((SRC_DIR / "documents").rglob("*.pdf"))
    print(f"Found {len(pdfs)} original PDFs in {SRC_DIR}")

    for name, (kind, strength) in CONDITIONS.items():
        out = OUT_ROOT / name
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True)

        for csv_name in ("project_records.csv", "ground_truth.csv"):
            shutil.copy(SRC_DIR / csv_name, out / csv_name)

        rng = np.random.default_rng(SEED)
        for pdf in pdfs:
            relative = pdf.relative_to(SRC_DIR)
            degrade_pdf(pdf, out / relative, kind, strength, rng)

        print(f"Created {name} ({kind}, strength {strength})")

    print(f"\nDone. Damaged copies are in {OUT_ROOT}")


if __name__ == "__main__":
    main()