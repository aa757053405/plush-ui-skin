#!/usr/bin/env python3
"""把中文字体裁成"页面实际用到的字"，用于毛绒/圆体类装饰字体。

用法:
    python3 subset_font.py <page.html> <font.ttf> <out.woff2> [--extra "额外字符"]

中文全量字体 3~8MB，直接引入会拖垮移动端；按页内字符裁剪后通常 40~120KB。

要点：
- 字符集取自 HTML 全文，因此既覆盖静态文案，也覆盖 <script> 里 JS 生成的文案
  （按钮文字、"已复制"、空态提示等通常都在 JS 字面量里）。
- 但覆盖不了运行时从接口拿到的数据（题目、答案、用户输入的暗号），
  所以装饰字体只能用在固定文案上；动态文本（.q/.ans/.spTitle）必须用系统字体，
  否则缺字会逐字回退，出现"半截字体"的脏画面。
- 字体里没有 emoji，"📋""⚡" 等会回退到系统 emoji 字体，属正常。

依赖: pip install fonttools brotli
"""
import argparse
import pathlib
import re
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("font")
    ap.add_argument("out")
    ap.add_argument("--extra", default="", help="显式追加的字符")
    args = ap.parse_args()

    try:
        from fontTools import subset
    except ImportError:
        sys.exit("需要 fonttools: pip install fonttools brotli")
    try:
        import brotli  # noqa: F401
    except ImportError:
        sys.exit("输出 woff2 需要 brotli: pip install brotli")

    text = pathlib.Path(args.html).read_text(encoding="utf-8")
    # 去掉标签与转义，只保留肉眼可见字符，避免把整段 markup 都塞进字符集
    plain = re.sub(r"<[^>]+>", "", text)
    chars = set(plain) | set(args.extra)
    chars |= set("0123456789"
                 "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                 "·—…、。，！？：；（）《》“”‘’【】￥%+-×/\\@#&*=~^_|<>[]{}  \n"
                 "✓✕★☆▶◀●○□■→←↑↓")
    chars = {c for c in chars if c.strip()}
    charset = "".join(sorted(chars))

    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.drop_tables += ["DSIG"]
    opts.name_IDs = ["*"]
    opts.notdef_outline = True

    font = subset.load_font(args.font, opts)
    ss = subset.Subsetter(options=opts)
    ss.populate(text=charset)
    ss.subset(font)
    subset.save_font(font, args.out, opts)

    size = pathlib.Path(args.out).stat().st_size
    print(f"字符数 {len(charset)} -> {args.out} {size / 1024:.1f}KB")
    if size > 400 * 1024:
        print("⚠ 体积偏大：确认页面里是否混进了大段文案，或改用 --extra 只收必要字符")


if __name__ == "__main__":
    main()
