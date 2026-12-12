"""歩行シミュレーション（真上から見た2次元の簡易版）

build_blockout.py が作った out/tsubaki_master.blend の当たり判定（col_*）を読み込み、
アバターを「半径 r の円」とみなして、出現位置からどこまで歩いて行けるかを調べる。

- 障害物：当たり判定のうち、上端が段差の上限（max_step）より高く、下端が2.0mより低いもの
- 各目的地について、たどり着けるアバターの最大半径を求める（= その道筋のいちばん狭い所の幅の半分）
- cluster のアバターの当たり判定の大きさは公式資料に書かれていないので、
  半径 0.25m（細め）/ 0.35m（標準として仮定）/ 0.45m（大きめ）の3段階で判定する

使い方:
  python verify_walkability.py        （bpy と scipy が入った Python で）
出力: out/walkability_report.md, out/walkability_map.png
"""
import json
import os

import bpy
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
P = json.load(open(os.path.join(HERE, "params.json"), encoding="utf-8"))
STEP = P["design_clearance_m"]["max_step"]
CELL = 0.05  # 5cm 格子
RADII = [0.25, 0.35, 0.45]

TARGETS = {
    "ダンスフロアの中央": (12.04, 12.89),
    "左のボックス席の通路": (2.8, 12.0),
    "VIPの中": (3.0, 2.5),
    "カウンターの前": (14.0, 3.6),
    "ビリヤードの横": (23.5, 3.0),
    "ロッカーの前": (28.0, 2.5),
    "DJブースの中": (24.8, 11.7),
    "カフェ（フードコーナー）": (25.0, 18.5),
    "厨房の中": (29.0, 18.5),
    "WC（女）の中": (7.0, 22.4),
    "WC（男）の中": (12.1, 22.4),
}


def load():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "tsubaki_master.blend"))
    boxes = []
    for ob in bpy.data.collections["COL_collision"].objects:
        if ob.type != "MESH":
            continue
        vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
        xs, ys, zs = [v.x for v in vs], [v.y for v in vs], [v.z for v in vs]
        if max(zs) <= STEP or min(zs) >= 2.0:
            continue  # 床、または頭より上
        boxes.append((ob.name, min(xs), max(xs), min(ys), max(ys)))
    sp = bpy.data.objects["SPAWN_entrance"].location
    return boxes, (sp.x, sp.y)


def main():
    boxes, spawn = load()
    x0, x1 = -0.5, max(b[2] for b in boxes) + 0.5
    y0, y1 = -0.5, max(b[4] for b in boxes) + 0.5
    nx, ny = int((x1 - x0) / CELL) + 1, int((y1 - y0) / CELL) + 1
    occ = np.zeros((ny, nx), bool)
    for _, a, b, c, d in boxes:
        occ[int((c - y0) / CELL):int(np.ceil((d - y0) / CELL)),
            int((a - x0) / CELL):int(np.ceil((b - x0) / CELL))] = True
    # 建物の外（外壁で囲まれた内側以外）は、外壁の当たり判定で区切られている
    dist = ndimage.distance_transform_edt(~occ) * CELL  # 各セルから最寄りの障害物までの距離

    def cell(p):
        return int((p[1] - y0) / CELL), int((p[0] - x0) / CELL)

    s = cell(spawn)

    def reachable(r):
        free = dist > r
        lab, _ = ndimage.label(free)
        return lab == lab[s] if free[s] else np.zeros_like(free)

    # 目的地ごとに、たどり着ける最大半径を 1cm 刻みで探す
    def max_radius(t):
        lo, hi = 0.0, float(dist[s])
        if not reachable(0.01)[cell(t)]:
            return 0.0
        for _ in range(12):
            mid = (lo + hi) / 2
            if reachable(mid)[cell(t)]:
                lo = mid
            else:
                hi = mid
        return lo

    reach = {r: reachable(r) for r in RADII}
    rows = []
    for name, t in TARGETS.items():
        mr = max_radius(t)
        marks = ["○" if reach[r][cell(t)] else "×" for r in RADII]
        rows.append((name, mr, marks))

    lines = ["# 歩行シミュレーションの結果（自動生成）", "",
             "真上から見た2次元の簡易版。アバターを半径 r の円とみなし、出現位置（入口）から歩いて行けるかを調べた。",
             f"当たり判定の箱 {len(boxes)} 個、格子 {CELL*100:.0f}cm。段差 {STEP}m 以下の物と、高さ2.0m以上の物は障害物にしていない。",
             "**cluster のアバターの当たり判定の大きさは公式資料にないので、半径は仮定。** テスト用スペースで実物を確かめる。", "",
             "| 行き先 | 通れる最大の幅（=最大半径×2） | r=0.25m | r=0.35m | r=0.45m |",
             "|---|---|---|---|---|"]
    for name, mr, marks in rows:
        lines.append(f"| {name} | {mr*2:.2f}m | " + " | ".join(marks) + " |")
    lines += ["", "見方：「通れる最大の幅」は、入口からそこまでの道筋で、いちばん狭い所の幅。○＝その太さのアバターでも行ける。"]
    with open(os.path.join(OUT, "walkability_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # 地図：灰＝障害物、緑＝r=0.35mで行ける所、黄＝r=0.25mなら行ける所
    from PIL import Image, ImageDraw
    img = np.full((ny, nx, 3), 40, np.uint8)
    img[reach[0.25]] = (230, 200, 60)
    img[reach[0.35]] = (80, 180, 90)
    img[occ] = (150, 150, 150)
    im = Image.fromarray(img[::-1])  # 上が奥（Y が大きい方）
    dr = ImageDraw.Draw(im)
    for name, t in list(TARGETS.items()) + [("spawn", spawn)]:
        cy, cx = cell(t)
        cy = ny - 1 - cy
        col = (255, 255, 255) if name == "spawn" else (220, 40, 40)
        dr.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=col)
    im = im.resize((nx * 2, ny * 2), Image.NEAREST)
    im.save(os.path.join(OUT, "walkability_map.png"))
    for name, mr, marks in rows:
        print(f"[walk] {name}: {mr*2:.2f}m {' '.join(marks)}")


main()
