"""DCT-QIM educational baseline; NOT a reproduction of Amrullah & Ernawan.
Run: python watermark_project.py --out results
"""
import argparse
import csv
import io
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.fft import dctn, idctn
from scipy.ndimage import uniform_filter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BLOCK = 8
POSITIONS = ((1, 2), (2, 1), (2, 2), (1, 3))  # zero-based row/column


def blocks(image):
    if image.ndim != 2 or min(image.shape) < 16:
        raise ValueError('Use a grayscale image at least 16 x 16 pixels.')
    h, w = image.shape
    if h % BLOCK or w % BLOCK:
        raise ValueError('Image dimensions must be multiples of 8.')
    return image.astype(np.float64).reshape(h//8, 8, w//8, 8).transpose(0, 2, 1, 3)


def unblock(array):
    h, w = array.shape[:2]
    return array.transpose(0, 2, 1, 3).reshape(h*8, w*8)


def expected_bits(shape, seed):
    # Reproducible experimental sequence, NOT a cryptographic key generator.
    return np.random.default_rng(seed).integers(0, 2, (*shape, len(POSITIONS)))


def embed(image, delta=24.0, seed=2026):
    if delta <= 0:
        raise ValueError('delta must be positive')
    coef = dctn(blocks(image)-128, axes=(-2, -1), norm='ortho')
    bits = expected_bits(coef.shape[:2], seed)
    for k, (r, c) in enumerate(POSITIONS):
        # Nearest point on the parity-specific quantization lattice.
        z = coef[..., r, c] / delta
        coef[..., r, c] = delta * (2*np.rint((z-bits[..., k])/2)+bits[..., k])
    return np.clip(np.rint(unblock(idctn(coef, axes=(-2, -1), norm='ortho'))+128), 0, 255).astype(np.uint8)


def detect(image, delta=24.0, seed=2026, min_mismatches=1):
    if delta <= 0 or not 1 <= min_mismatches <= len(POSITIONS):
        raise ValueError('Invalid quantization step or mismatch threshold')
    coef = dctn(blocks(image)-128, axes=(-2, -1), norm='ortho')
    expected = expected_bits(coef.shape[:2], seed)
    actual = np.stack([np.rint(coef[..., r, c]/delta).astype(np.int64) % 2
                       for r, c in POSITIONS], axis=-1)
    mismatches = (actual != expected).sum(axis=-1)
    return mismatches >= min_mismatches, mismatches


def save_image(array, path):
    Image.fromarray(array).save(path)


def load_image(path):
    with Image.open(path) as im:
        gray = np.asarray(im.convert('L'))
    h, w = gray.shape
    h, w = h-h%8, w-w%8
    if min(h, w) < 16:
        raise ValueError(f'{path}: must be at least 16 x 16')
    return gray[:h, :w].copy()  # explicit bottom/right crop, no rescaling


def jpeg(image, quality):
    buf = io.BytesIO()
    Image.fromarray(image).save(buf, format='JPEG', quality=quality)
    buf.seek(0)
    with Image.open(buf) as im:
        return np.asarray(im.convert('L')).copy()


def quality_metrics(original, watermarked):
    a, b = original.astype(float), watermarked.astype(float)
    mse = np.mean((a-b)**2)
    psnr = float(10*np.log10(255**2/mse)) if mse else float('inf')
    # Local SSIM: 7x7 uniform window, sample covariance; remove border.
    mean_a, mean_b = uniform_filter(a, 7), uniform_filter(b, 7)
    cov_norm = 49/48
    var_a = cov_norm*(uniform_filter(a*a, 7)-mean_a**2)
    var_b = cov_norm*(uniform_filter(b*b, 7)-mean_b**2)
    cov = cov_norm*(uniform_filter(a*b, 7)-mean_a*mean_b)
    c1, c2 = (0.01*255)**2, (0.03*255)**2
    smap = ((2*mean_a*mean_b+c1)*(2*cov+c2))/((mean_a**2+mean_b**2+c1)*(var_a+var_b+c2))
    return psnr, float(smap[3:-3, 3:-3].mean())


def block_truth(pixel_mask):
    return blocks(pixel_mask).any(axis=(-2, -1))


def scores(truth, prediction):
    tp = int(np.sum(truth & prediction)); fp = int(np.sum(~truth & prediction))
    fn = int(np.sum(truth & ~prediction)); tn = int(np.sum(~truth & ~prediction))
    div = lambda x, y: float(x/y) if y else None
    # Absent-positive cases are undefined, not automatically perfect scores.
    return dict(tp=tp, fp=fp, fn=fn, tn=tn,
                precision=div(tp, tp+fp), recall=div(tp, tp+fn),
                f1=div(2*tp, 2*tp+fp+fn), fpr=div(fp, fp+tn),
                accuracy=div(tp+tn, tp+tn+fp+fn),
                predicted_fraction=float(prediction.mean()))


def tamper(image, kind, fraction):
    out = image.copy(); h, w = image.shape
    # Rectangles deliberately not aligned to the 8x8 grid.
    rh = max(2, min(h//2, int(h*np.sqrt(fraction))))
    rw = max(2, min(w//2, int(w*np.sqrt(fraction))))
    y, x = h//3+1, w//3+1
    before = out[y:y+rh, x:x+rw].copy()
    if kind == 'cover':
        out[y:y+rh, x:x+rw] = 30
    elif kind == 'paste':
        yy, xx = np.indices((rh, rw))
        out[y:y+rh, x:x+rw] = np.where(((xx//5+yy//5)%2)==0, 35, 220)
    else:
        raise ValueError('Unknown manipulation')
    mask = np.zeros_like(image, dtype=bool)
    mask[y:y+rh, x:x+rw] = out[y:y+rh, x:x+rw] != before
    return out, mask


def demo_images():
    # Self-generated scenes; no external dataset or downloaded asset required.
    n = 256
    y, x = np.indices((n, n))
    yield 'gradient', np.clip(40+0.45*x+0.25*y+15*np.sin(x/12), 20, 235).astype(np.uint8)
    rng = np.random.default_rng(8)
    texture = 128+30*np.sin(x/7)+25*np.cos(y/11)+rng.normal(0, 12, (n,n))
    yield 'texture', np.clip(texture, 20, 235).astype(np.uint8)
    im = Image.new('L', (n,n), 190); dr = ImageDraw.Draw(im)
    dr.rectangle((35,90,200,220), fill=95)
    dr.polygon([(20,90),(118,25),(220,90)], fill=60)
    dr.rectangle((70,120,105,155), fill=180)
    dr.rectangle((130,120,165,155), fill=180)
    dr.rectangle((105,170,140,220), fill=45)
    yield 'house', np.asarray(im)


def plot_panel(original, watermarked, received, gt, pred, destination):
    fig, axes = plt.subplots(1, 5, figsize=(15, 3))
    expanded = np.repeat(np.repeat(pred, 8, 0), 8, 1)
    overlay = np.stack([received]*3, axis=-1).copy()
    overlay[expanded] = (255, 30, 30)
    for ax, img, title in zip(axes, [original, watermarked, received, gt*255, overlay],
                             ['Original', 'Watermarked', 'Received', 'True edit mask', 'Flagged blocks']):
        ax.imshow(img, cmap='gray', vmin=0, vmax=255); ax.set_title(title); ax.axis('off')
    fig.tight_layout(); fig.savefig(destination, dpi=130); plt.close(fig)


def run(args):
    if not args.deltas or any(d <= 0 for d in args.deltas):
        raise ValueError('All deltas must be positive')
    if not 1 <= args.min_mismatches <= 4:
        raise ValueError('min-mismatches must be 1..4')
    if any(not 1 <= q <= 100 for q in args.qualities):
        raise ValueError('JPEG qualities must be 1..100')
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    if args.input:
        paths = sorted(p for p in Path(args.input).iterdir()
                       if p.suffix.lower() in ('.png','.jpg','.jpeg','.bmp','.tif','.tiff'))
        if not paths:
            raise ValueError('No supported images in input folder')
        images = [(f'{i:03d}_{p.stem}', load_image(p)) for i, p in enumerate(paths)]
    else:
        images = list(demo_images())
    rows = []
    for name, original in images:
        for delta in args.deltas:
            folder = out/f'{name}_d{delta:g}'; folder.mkdir(exist_ok=True)
            save_image(original, folder/'original.png')
            t0 = time.perf_counter(); wm = embed(original, delta, args.seed)
            embed_ms = (time.perf_counter()-t0)*1000
            save_image(wm, folder/'watermarked.png')
            wm = load_image(folder/'watermarked.png')  # verify actual saved PNG
            psnr, ssim = quality_metrics(original, wm)
            empty = np.zeros_like(original, bool)
            cases = [('clean', wm, empty)]
            for q in args.qualities:
                cases.append((f'jpeg_q{q}', jpeg(wm,q), empty))
            for kind in ('cover','paste'):
                for fraction in (0.05, 0.15):
                    edited, mask = tamper(wm, kind, fraction)
                    label = f'{kind}_{int(fraction*100)}pct'
                    cases.append((label, edited, mask))
                    for q in args.qualities:
                        cases.append((f'{label}_jpeg_q{q}', jpeg(edited,q), mask))
            for label, received, mask in cases:
                t0 = time.perf_counter()
                pred, mismatch = detect(received, delta, args.seed, args.min_mismatches)
                detect_ms = (time.perf_counter()-t0)*1000
                truth = block_truth(mask)
                row = dict(image=name, delta=delta, case=label, psnr=psnr, ssim=ssim,
                           embed_ms=embed_ms, detect_ms=detect_ms,
                           actual_edited_fraction=float(mask.mean()), **scores(truth,pred))
                rows.append(row)
                save_image(received, folder/f'{label}_received.png')
                save_image(mask.astype(np.uint8)*255, folder/f'{label}_truth.png')
                save_image(np.repeat(np.repeat(pred,8,0),8,1).astype(np.uint8)*255,
                           folder/f'{label}_prediction.png')
                if label in ('clean', 'jpeg_q85', 'cover_15pct', 'paste_15pct_jpeg_q85'):
                    plot_panel(original, wm, received, mask, pred, folder/f'{label}_panel.png')
            print(f'{name}, delta={delta:g}: PSNR={psnr:.2f}, SSIM={ssim:.4f}')
    with (out/'metrics.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    settings = dict(vars(args), block_size=8, positions=POSITIONS,
                    source='educational QIM baseline, NOT original-paper reproduction',
                    metrics_unit='8x8 block; ground truth is any actually modified pixel',
                    jpeg_truth='pre-JPEG intentional edits; JPEG differences are not labeled edits',
                    numpy_version=np.__version__)
    (out/'settings.json').write_text(json.dumps(settings, indent=2), encoding='utf-8')
    fig, axes = plt.subplots(1,2,figsize=(11,4))
    for label in ['clean']+[f'jpeg_q{q}' for q in args.qualities]:
        vals = [np.mean([r['fpr'] for r in rows if r['case']==label and r['delta']==d]) for d in args.deltas]
        axes[0].plot(args.deltas, vals, marker='o', label=label)
    axes[0].set(xlabel='Quantization step', ylabel='False-positive rate', ylim=(-0.02,1.02)); axes[0].legend()
    for label in ('cover_15pct','paste_15pct_jpeg_q85'):
        vals = [np.mean([r['f1'] for r in rows if r['case']==label and r['delta']==d and r['f1'] is not None])
                if any(r['case']==label for r in rows) else np.nan for d in args.deltas]
        axes[1].plot(args.deltas, vals, marker='o', label=label)
    axes[1].set(xlabel='Quantization step', ylabel='Block F1', ylim=(-0.02,1.02)); axes[1].legend()
    fig.tight_layout(); fig.savefig(out/'summary.png', dpi=150); plt.close(fig)
    print(f'Saved {len(rows)} rows to {out / "metrics.csv"}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', help='Folder of your own images; omit for generated scenes')
    parser.add_argument('--out', default='results')
    parser.add_argument('--deltas', type=float, nargs='+', default=[16,24,40])
    parser.add_argument('--qualities', type=int, nargs='+', default=[95,85,75])
    parser.add_argument('--seed', type=int, default=2026)
    parser.add_argument('--min-mismatches', type=int, default=1)
    run(parser.parse_args())
