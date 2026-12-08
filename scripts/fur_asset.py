#!/usr/bin/env python3
"""毛绒素材后处理：下载 → 按 alpha 裁边 → 缩放 → webp，并输出文字居中所需的偏移量。

用法:
    python3 fur_asset.py <src> <out.webp> --width 1040 [--pad 6] [--quality 90]
    python3 fur_asset.py <src> --analyze

src 可以是 http(s) 链接（自动跟随 302）或本地图片路径。

为什么要这一步：图像模型给的毛绒件四周留白不统一、常带白底，
直接采样会把留白/白边算进尺寸；先按 alpha 包围盒裁掉，才能用
"素材原始宽高比 = 元素显示宽高比" 的方式显示，避免非等比拉伸把毛边拉变形。

--analyze 会打印 alpha 质心相对几何中心的偏移（百分比）。
毛绒件的光影通常不是上下对称的（顶部雪/高光、底部重阴影），
叠字时按这个偏移量给文字加 padding-bottom 或 padding-top，
才能让文字真正落在"肉眼看到的中心"。
"""
import argparse
import io
import os
import sys
import urllib.request

try:
    from PIL import Image
    import numpy as np
except ImportError:
    sys.exit("需要 Pillow 与 numpy: pip install pillow numpy")


def load(src: str) -> Image.Image:
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
        return Image.open(io.BytesIO(data))
    return Image.open(src)


def analyze(im: Image.Image, name: str = "") -> dict:
    a = np.array(im.convert("RGBA"))
    alpha = a[..., 3]
    ys, xs = np.where(alpha > 8)
    if len(xs) == 0:
        sys.exit("图片全透明，无法裁边")
    box = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    sub = alpha[box[1]:box[3], box[0]:box[2]].astype(float)
    h, w = sub.shape
    total = sub.sum() or 1.0
    cx = float((sub.sum(axis=0) * np.arange(w)).sum() / total)
    cy = float((sub.sum(axis=1) * np.arange(h)).sum() / total)
    dx = (cx - w / 2) / w * 100
    dy = (cy - h / 2) / h * 100
    # 白底残留检测：四角若有不透明白色像素，说明需要先抠图
    rgb = a[..., :3].astype(int)
    opaque = alpha > 240
    near_white = ((rgb > 246).all(axis=2)) & opaque
    white_ratio = near_white.sum() / max(opaque.sum(), 1)
    print("[{}] 裁后 {}x{} 比例 {:.3f}".format(name or "img", w, h, w / h))
    if dy > 1:
        tip = "padding-top 约 {:.0f}px（按 60px 高度算）".format(dy / 100 * 60)
    elif dy < -1:
        tip = "padding-bottom 约 {:.0f}px（按 60px 高度算）".format(-dy / 100 * 60)
    else:
        tip = "接近对称，直接 flex 居中即可"
    print("    alpha 质心偏移 dx={:+.1f}% dy={:+.1f}%  -> 叠字补偿: {}".format(dx, dy, tip))
    if white_ratio > 0.02:
        print(f"    ⚠ 不透明区域有 {white_ratio * 100:.1f}% 近白像素：大概率是白底未抠，先跑 mediakit remove-image-background")
    return {"box": box, "w": w, "h": h, "dx": dx, "dy": dy}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--width", type=int, default=1040, help="输出宽度，按原始比例算高度")
    ap.add_argument("--pad", type=int, default=0, help="裁边后再补的透明边（像素，防止投影被切）")
    ap.add_argument("--quality", type=int, default=90)
    ap.add_argument("--analyze", action="store_true", help="只分析不输出")
    args = ap.parse_args()

    im = load(args.src).convert("RGBA")
    info = analyze(im, os.path.basename(args.src))
    if args.analyze:
        return
    if not args.out:
        sys.exit("需要输出路径")

    a = np.array(im)
    box = info["box"]
    sub = a[box[1]:box[3], box[0]:box[2]]
    out = Image.fromarray(sub)
    if args.pad:
        canvas = Image.new("RGBA", (out.width + args.pad * 2, out.height + args.pad * 2), (0, 0, 0, 0))
        canvas.paste(out, (args.pad, args.pad))
        out = canvas
    w = args.width
    h = max(1, round(out.height * w / out.width))
    out = out.resize((w, h), Image.LANCZOS)
    out.save(args.out, "WEBP", quality=args.quality, method=6)
    print(f"    已输出 {args.out} {w}x{h} 比例 {w / h:.3f} "
          f"{os.path.getsize(args.out) / 1024:.1f}KB")


if __name__ == "__main__":
    main()
