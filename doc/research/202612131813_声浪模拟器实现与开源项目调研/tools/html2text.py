"""把本地 HTML 文件转成纯文本。用法: python -I html2text.py <输入.html> <输出.txt>

保留表格结构（单元格之间用 " | " 连接），丢弃 script/style 块。
只依赖标准库；以隔离模式（-I）运行，路径都通过参数传入。
"""
import re
import sys
from html.parser import HTMLParser

BLOCK = {"p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "br", "table", "dt", "dd", "section", "ul", "ol"}
SKIP = ("script", "style", "noscript", "svg")


class Conv(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0
        self.in_pre = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        if self.skip:
            return
        if tag == "pre":
            self.in_pre += 1
        if tag in ("td", "th"):
            self.out.append(" | ")
        elif tag in BLOCK:
            self.out.append("\n")
        elif tag in ("h1", "h2", "h3", "h4"):
            self.out.append("## ")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        if self.skip:
            return
        if tag == "pre":
            self.in_pre = max(0, self.in_pre - 1)
        if tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_pre:
            self.out.append(data)
        else:
            self.out.append(re.sub(r"\s+", " ", data))


def main():
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, "rb") as f:
        raw = f.read().decode("utf-8", errors="replace")
    c = Conv()
    c.feed(raw)
    lines = [ln.rstrip() for ln in "".join(c.out).split("\n")]
    res = []
    blank = 0
    for ln in lines:
        if ln.strip() in ("|", ""):
            blank += 1
            if blank > 1:
                continue
        else:
            blank = 0
        res.append(ln)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(res))


if __name__ == "__main__":
    main()
