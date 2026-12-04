"""Build platform diagrams from the versioned node descriptions."""
from base64 import b64encode
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "architecture" / "diagrams"


def layout(title, nodes):
    slots = [(35,155),(414,155),(794,155),(794,319),(414,319)]
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="1146" height="500" viewBox="0 0 1146 500" role="img" aria-labelledby="title">
<title id="title">{escape(title)}</title>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L10 5 0 10z" fill="#527386"/></marker></defs>
<rect width="1146" height="500" fill="#ecf3f7"/>
<rect width="1146" height="111" fill="#101d2d"/>
<text x="35" y="38" fill="#aac8dd" font-family="Arial,sans-serif" font-size="15" font-weight="700">AWS CONTAINER PLATFORM  /  03 OF 07</text>
<text x="34" y="83" fill="#f2f8fc" font-family="Arial,sans-serif" font-size="34" font-weight="700">{escape(title)}</text>''']
    if title == "High-level AWS architecture":
        for path in ("M171 155V133H953V155", "M571 273L571 289H760V382H794", "M950 273V319", "M794 378H730"):
            parts.append(f'<path d="{path}" fill="none" stroke="#527386" stroke-width="2" marker-end="url(#arrow)"/>')
    else:
        for index in range(len(nodes)-1):
            ax, ay = slots[index]
            bx, by = slots[index+1]
            if ax == bx:
                path = f"M{ax+157} {ay+118}V{by}"
            elif ax < bx:
                path = f"M{ax+316} {ay+59}H{bx}"
            else:
                path = f"M{ax} {ay+59}H{bx+316}"
            parts.append(f'<path d="{path}" fill="none" stroke="#527386" stroke-width="2" marker-end="url(#arrow)"/>')
    for index, (name, caption, *icon) in enumerate(nodes):
        x, y = slots[index]
        parts.append(f'<rect x="{x}" y="{y}" width="316" height="118" rx="10" fill="white" stroke="#a7bac8"/>')
        xpos = x+20
        if icon:
            asset = ROOT / "assets" / "aws" / f"{icon[0]}.svg"
            encoded = b64encode(asset.read_bytes()).decode()
            parts.append(f'<image x="{x+20}" y="{y+33}" width="45" height="45" href="data:image/svg+xml;base64,{encoded}"/>')
            xpos = x+80
        parts.append(f'<text x="{xpos}" y="{y+44}" fill="#12283d" font-family="Arial,sans-serif" font-size="19" font-weight="700">{escape(name)}</text>')
        for offset,line in enumerate(caption.split("|")):
            parts.append(f'<text x="{xpos}" y="{y+72+offset*20}" fill="#3f5c72" font-family="Arial,sans-serif" font-size="13">{escape(line)}</text>')
    return "\n".join(parts+["</svg>",""])


def main():
    for key,(title,*nodes) in json.loads((DIAGRAMS/"source.json").read_bytes()).items():
        (DIAGRAMS/f"{key}.svg").write_bytes(layout(title,nodes).encode())
        mmd=["flowchart LR"]
        for index,(name,caption,*_) in enumerate(nodes):
            detail=escape(caption).replace("|","<br/>")
            mmd.append(f'    n{index}["{escape(name)}<br/>{detail}"]')
            if index and key != "high-level":
                mmd.append(f"    n{index-1} --> n{index}")
        if key == "high-level":
            mmd += ["    n0 --> n2", "    n1 -. approved deployment .-> n3", "    n2 --> n3", "    n3 --> n4"]
        (DIAGRAMS/f"{key}.mmd").write_bytes(("\n".join(mmd)+"\n").encode())


if __name__=="__main__":
    main()
