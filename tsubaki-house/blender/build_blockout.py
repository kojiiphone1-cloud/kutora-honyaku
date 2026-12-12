"""ツバキハウス ブロックアウト生成スクリプト（1 Blender単位 = 1m）

使い方:
  blender --background --python build_blockout.py -- [--out DIR] [--no-export] [--render]
  （bpy モジュールを入れた Python からでも python build_blockout.py で動く）

params.json を読み込んで、次のものを作る:
  - COL_visual    : 見た目用の箱（壁・家具・ダンスフロア）。当たり判定なし
  - COL_collision : 当たり判定用の簡易メッシュ（床、外壁、通れない家具）
  - LOGO          : 差し替えられるロゴの板（ロゴごとにマテリアル1つ・画像1枚）
  - REF           : 見取り図の画像を貼った板（references/ にある場合だけ）
出力（ファイル名の既定値）:
  DIR/tsubaki_master.blend
  DIR/export/cluster/tsubaki_cluster.fbx   （--no-export で省略）
  DIR/clearance_report.md                  （主な動線の幅のチェック結果）
  DIR/preview_top.png                      （--render のとき、真上からの図）
寸法の値はすべて params.json にある。ここに数字を直接書き込まない。
"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = os.path.join(HERE, "out")
    export = True
    render = False
    i = 0
    while i < len(argv):
        if argv[i] == "--out":
            out = os.path.abspath(argv[i + 1]); i += 1
        elif argv[i] == "--no-export":
            export = False
        elif argv[i] == "--render":
            render = True
        i += 1
    return out, export, render


P = json.load(open(os.path.join(HERE, "params.json"), encoding="utf-8"))
X0, X1, Y0, Y1 = P["plan"]["outline_px"]
S = P["plan"]["m_per_px"]
W = (X1 - X0) * S          # 間口
D = (Y1 - Y0) * S          # 奥行き
H = P["heights_m"]
C = P["design_clearance_m"]


def rect_m(px):
    """見取り図のピクセル矩形 [x1,x2,y1,y2]（yは下向き）→ (xmin, xmax, ymin, ymax) [m]"""
    x1, x2, y1, y2 = px
    return ((x1 - X0) * S, (x2 - X0) * S, (Y1 - y2) * S, (Y1 - y1) * S)


def zone(name):
    r = rect_m(P["zones_px"][name])
    if name == "dance_floor" and P.get("dance_floor_mode") == "cautious":
        cw, cd = P["dance_floor_cautious_m"]
        cx, cy = (r[0] + r[1]) / 2, (r[2] + r[3]) / 2
        r = (cx - cw / 2, cx + cw / 2, cy - cd / 2, cy + cd / 2)
    return r


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"
    cols = {}
    for n in ("COL_visual", "COL_collision", "LOGO", "REF"):
        c = bpy.data.collections.new(n)
        sc.collection.children.link(c)
        cols[n] = c
    return cols


_mats = {}


def mat(name, rgba):
    if name not in _mats:
        m = bpy.data.materials.new(name)
        m.diffuse_color = rgba
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = rgba
        _mats[name] = m
    return _mats[name]


def box(name, col, xmin, xmax, ymin, ymax, zmin, zmax, material=None):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = xmin + (v.co.x + 0.5) * (xmax - xmin)
        v.co.y = ymin + (v.co.y + 0.5) * (ymax - ymin)
        v.co.z = zmin + (v.co.z + 0.5) * (zmax - zmin)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def cylinder(name, col, cx, cy, r, h, material=None):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=r, depth=h)
    for v in bm.verts:
        v.co.x += cx; v.co.y += cy; v.co.z += h / 2
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def build(cols):
    vis, colc = cols["COL_visual"], cols["COL_collision"]
    m_floor = mat("M_floor_checker_TBD", (0.55, 0.55, 0.55, 1))
    m_dance = mat("M_dancefloor_TBD", (0.35, 0.22, 0.12, 1))
    m_wall = mat("M_wall_TBD", (0.85, 0.82, 0.74, 1))
    m_furn = mat("M_furniture_TBD", (0.2, 0.2, 0.25, 1))
    m_booth = mat("M_booth_TBD", (0.9, 0.9, 0.9, 1))
    m_chrome = mat("M_chrome_TBD", (0.75, 0.75, 0.78, 1))
    m_col = mat("M_collision", (1, 0, 1, 0.3))
    t = 0.2  # 外壁の厚み（ブロックアウト用）
    ceil = H["visual_ceiling"]

    # 床と外壁
    box("floor", vis, 0, W, 0, D, -0.05, 0, m_floor)
    for n, r in {"wall_front": (0, W, -t, 0), "wall_back": (0, W, D, D + t),
                 "wall_left": (-t, 0, 0, D), "wall_right": (W, W + t, 0, D)}.items():
        box(n, vis, *r, 0, ceil, m_wall)
        box("col_" + n, colc, *r, 0, max(ceil, C["collision_ceiling"]), m_col)
    box("col_floor", colc, 0, W, 0, D, -0.2, 0, m_col)

    # ダンスフロア
    df = zone("dance_floor")
    box("dance_floor", vis, *df, 0, max(H["dance_floor_raise"], 0.01), m_dance)

    # 家具・設備（見た目用と当たり判定用）
    items = [
        ("pa_1", "pa", m_furn), ("pa_2", "pa", m_furn),
        ("bar_counter", "bar_counter", m_furn), ("back_bar", "back_bar", m_furn),
        ("dj_console", "dj_console", m_booth), ("cafe_counter", "cafe_counter", m_furn),
        ("reception", "reception", m_furn), ("lockers", "lockers", m_chrome),
        ("billiards", "billiards", m_furn), ("soccer_game", "soccer_game", m_furn),
    ]
    boxes = set(P.get("box_seat_zones", []))
    items += [(k, "seat", m_furn) for k in P["zones_px"] if k.startswith("seat_") and k not in boxes]
    for z, hk, m in items:
        r = zone(z)
        box(z, vis, *r, 0, H[hk], m)
        box("col_" + z, colc, *r, 0, H[hk], m_col)

    # ボックス席：向かい合うベンチ2つ＋間のテーブル（通路側には席なし）
    m_sofa = mat("M_sofa_TBD", (0.45, 0.08, 0.1, 1))
    for z in sorted(boxes):
        r = zone(z)
        bd = 0.55  # ベンチの奥行き（仮）
        box(z + "_bench_a", vis, r[0], r[1], r[2], r[2] + bd, 0, H["seat"], m_sofa)
        box(z + "_bench_b", vis, r[0], r[1], r[3] - bd, r[3], 0, H["seat"], m_sofa)
        cy = (r[2] + r[3]) / 2
        box(z + "_table", vis, r[0], r[1] - 0.25, cy - 0.3, cy + 0.3, 0, H["box_table"], m_furn)
        box("col_" + z, colc, *r, 0, H["seat"], m_col)

    # 周りのルーバー天井（見た目だけ。ダンスフロアの上は開ける。当たり判定なし）
    m_louver = mat("M_louver_ceiling_TBD", (0.55, 0.42, 0.28, 1))
    lz = H["louver_ceiling"]
    for n, r in {"louver_front": (0, W, 0, df[2]), "louver_back": (0, W, df[3], D),
                 "louver_left": (0, df[0], df[2], df[3]), "louver_right": (df[1], W, df[2], df[3])}.items():
        ob = box(n, vis, *r, lz, lz + 0.05, m_louver)
        ob.hide_viewport = False

    # DJブース：腰壁（フロア側を除く3方向）＋入口の開口
    bx = zone("dj_booth"); tw = 0.1
    for n, r in {"booth_wall_back": (bx[1] - tw, bx[1], bx[2], bx[3]),
                 "booth_wall_top": (bx[0], bx[1], bx[3] - tw, bx[3])}.items():
        box(n, vis, *r, 0, H["dj_booth_wall"], m_booth)
        box("col_" + n, colc, *r, 0, H["dj_booth_wall"], m_col)
    # 下側の壁には、通れる幅（door_width）の開口を設ける
    gap = C["door_width"]
    box("booth_wall_bottom", vis, bx[0], bx[1] - gap - tw, bx[2], bx[2] + tw, 0, H["dj_booth_wall"], m_booth)
    box("col_booth_wall_bottom", colc, bx[0], bx[1] - gap - tw, bx[2], bx[2] + tw, 0, H["dj_booth_wall"], m_col)

    # VIPの間仕切り（右側と奥側）
    vp = zone("vip")
    for n, r in {"vip_part_right": (vp[1] - tw, vp[1], vp[2], vp[3] - tw - gap),
                 "vip_part_back": (vp[0], vp[1], vp[3] - tw, vp[3])}.items():
        box(n, vis, *r, 0, H["vip_partition"], m_furn)
        box("col_" + n, colc, *r, 0, H["vip_partition"], m_col)

    # 厨房（壁で囲む。入口は開口）
    kt = zone("kitchen")
    box("kitchen_wall_left", vis, kt[0], kt[0] + tw, kt[2] + tw + gap, kt[3], 0, H["kitchen_wall"], m_wall)
    box("col_kitchen_wall_left", colc, kt[0], kt[0] + tw, kt[2] + tw + gap, kt[3], 0, H["kitchen_wall"], m_col)
    box("kitchen_wall_bottom", vis, kt[0], kt[1], kt[2], kt[2] + tw, 0, H["kitchen_wall"], m_wall)
    box("col_kitchen_wall_bottom", colc, kt[0], kt[1], kt[2], kt[2] + tw, 0, H["kitchen_wall"], m_col)

    # 丸テーブル・スツール
    for i, (px, py) in enumerate(P["round_tables_px"]):
        x, y = (px - X0) * S, (Y1 - py) * S
        cylinder(f"round_table_{i+1}", vis, x, y, 0.3, H["round_table"], m_chrome)
        cylinder(f"col_round_table_{i+1}", colc, x, y, 0.3, H["round_table"], m_col)
    for i, (px, py) in enumerate(P["stools_px"]):
        x, y = (px - X0) * S, (Y1 - py) * S
        cylinder(f"stool_{i+1}", vis, x, y, 0.18, H["stool"], m_chrome)

    # WC（店舗の外形の外、コア側。入口の開口を設ける）
    for n, px in P["core_rooms_px"].items():
        x1, x2, y1, y2 = px
        r = ((x1 - X0) * S, (x2 - X0) * S, D, D + (y2 - y1) * S)
        box(n + "_floor", vis, *r, -0.05, 0, m_floor)
        box(n + "_wall_back", vis, r[0], r[1], r[3], r[3] + tw, 0, ceil, m_wall)
        box("col_" + n + "_wall_back", colc, r[0], r[1], r[3], r[3] + tw, 0, ceil, m_col)
        box("col_" + n + "_floor", colc, *r, -0.2, 0, m_col)
        for k, (xa, xb) in {"l": (r[0] - tw, r[0]), "r": (r[1], r[1] + tw)}.items():
            box(f"{n}_wall_{k}", vis, xa, xb, D, r[3] + tw, 0, ceil, m_wall)
            box(f"col_{n}_wall_{k}", colc, xa, xb, D, r[3] + tw, 0, max(ceil, C["collision_ceiling"]), m_col)

    # 店舗とWCをつなぐ開口：奥の壁のうちWCの前の部分を当たり判定から外す
    for side in ("wall_back", "col_wall_back"):
        ob = bpy.data.objects[side]
        bpy.data.objects.remove(ob)
    edges = [0.0]
    for px in P["core_rooms_px"].values():
        a, b = (px[0] - X0) * S, (px[1] - X0) * S
        mid = (a + b) / 2
        edges += [mid - gap / 2, mid + gap / 2]
    edges.append(W)
    for i in range(0, len(edges), 2):
        a, b = edges[i], edges[i + 1]
        box(f"wall_back_{i//2}", vis, a, b, D, D + t, 0, ceil, m_wall)
        box(f"col_wall_back_{i//2}", colc, a, b, D, D + t, 0, max(ceil, C["collision_ceiling"]), m_col)

    # 当たり判定コレクションは、見た目には表示しない
    for ob in colc.objects:
        ob.display_type = "WIRE"
        ob.hide_render = True


def build_logos(cols):
    lc = cols["LOGO"]
    for name, spec in P["logos"].items():
        w, h = spec["size_m"]
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        ob = bpy.context.active_object
        ob.name = name
        for c in ob.users_collection:
            c.objects.unlink(ob)
        lc.objects.link(ob)
        ob.scale = (w, h, 1)
        ob.location = spec["pos_m"]
        rx = math.radians(90) if spec.get("vertical") else 0
        ob.rotation_euler = (rx, 0, math.radians(spec.get("rot_z_deg", 0)))
        m = bpy.data.materials.new("M_" + name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex_path = os.path.join(HERE, "..", spec["texture"])
        if os.path.exists(tex_path):
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(tex_path)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        else:
            bsdf.inputs["Base Color"].default_value = (1, 0.1, 0.5, 1)
        ob.data.materials.append(m)


def build_ref(cols):
    img = os.path.join(ROOT, "references", "p03_floorplan_blogger.jpg")
    if not os.path.exists(img):
        return
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    ob = bpy.context.active_object
    ob.name = "REF_floorplan"
    for c in ob.users_collection:
        c.objects.unlink(ob)
    cols["REF"].objects.link(ob)
    im = bpy.data.images.load(img)
    iw, ih = im.size
    # 画像は3倍拡大前のピクセル。外形の位置は3倍拡大後のピクセルなので 1/3 にして合わせる
    full_w, full_h = iw * 3 * S, ih * 3 * S
    ob.scale = (full_w, full_h, 1)
    ob.location = (full_w / 2 - X0 * S, D - (full_h / 2 - Y0 * S), -0.1)
    m = bpy.data.materials.new("M_REF")
    m.use_nodes = True
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = im
    m.node_tree.links.new(t.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials.append(m)
    ob.hide_render = True


def build_markers(cols):
    """Unity側でSpawnPointを置くための目印（空のオブジェクト）"""
    sp = P["spawn_m"]
    for name, key in (("SPAWN_entrance", "entrance"), ("SPAWN_look", "look_at")):
        ob = bpy.data.objects.new(name, None)
        ob.empty_display_type = "ARROWS"
        ob.location = sp[key]
        cols["COL_visual"].objects.link(ob)


def clearance_report(out):
    lines = ["# 動線の幅チェック（自動生成）", "",
             f"dance_floor_mode = `{P.get('dance_floor_mode')}`。寸法は params.json の値（確認済みの推定値と仮の値）から計算した。", "",
             "| 区間 | 実際の幅 | 必要な幅 | 判定 |", "|---|---|---|---|"]
    ng = 0
    for g in P["main_route_gaps"]:
        a, b = zone(g["a"]), zone(g["b"])
        if g["axis"] == "x":
            gap = max(b[0] - a[1], a[0] - b[1])
        else:
            gap = max(b[2] - a[3], a[2] - b[3])
        need = C[g["need"]]
        ok = gap >= need
        ng += 0 if ok else 1
        lines.append(f"| {g['name']} | {gap:.2f}m | {need:.2f}m（{g['need']}） | {'OK' if ok else '**不足**'} |")
    lines += ["", f"不足：{ng}か所。不足している区間があれば、家具を動かすかゾーンを縮めて調整する（production-spec.md 3：歩けることを優先）。"]
    with open(os.path.join(out, "clearance_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return ng


def render_top(out):
    sc = bpy.context.scene
    cam_data = bpy.data.cameras.new("cam_top")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(W, D + 4) * 1.05
    cam = bpy.data.objects.new("cam_top", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (W / 2, (D + 3) / 2, 30)
    sc.camera = cam
    # GPUのない環境でも描けるように、CPUで動く Cycles を使う
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 16
    sun = bpy.data.objects.new("sun_top", bpy.data.lights.new("sun_top", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(20), math.radians(10), 0)
    sc.collection.objects.link(sun)
    world = bpy.data.worlds.new("W"); world.color = (0.05, 0.05, 0.05); sc.world = world
    sc.render.resolution_x = 1600
    sc.render.resolution_y = int(1600 * (D + 4) / W)
    sc.render.filepath = os.path.join(out, "preview_top.png")
    cols = bpy.data.collections
    cols["REF"].hide_render = True
    cols["COL_collision"].hide_render = True
    hidden = [ob for ob in bpy.data.objects if ob.name.startswith("louver_")]
    for ob in hidden:
        ob.hide_render = True
    bpy.ops.render.render(write_still=True)
    for ob in hidden:
        ob.hide_render = False


def main():
    out, export, render = parse_args()
    os.makedirs(out, exist_ok=True)
    cols = reset_scene()
    build(cols)
    build_logos(cols)
    build_ref(cols)
    build_markers(cols)
    ng = clearance_report(out)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "tsubaki_master.blend"))
    if export:
        ed = os.path.join(out, "export", "cluster")
        os.makedirs(ed, exist_ok=True)
        cols["REF"].hide_viewport = False
        for ob in cols["REF"].objects:
            ob.select_set(False)
        bpy.ops.object.select_all(action="DESELECT")
        for c in ("COL_visual", "COL_collision", "LOGO"):
            for ob in cols[c].objects:
                ob.select_set(True)
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(ed, "tsubaki_cluster.fbx"), use_selection=True,
            apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
            apply_unit_scale=True, object_types={"MESH", "EMPTY"})
        # Unityに取り込む用のフォルダにも置く（リポジトリに入れる）
        import shutil
        ud = os.path.join(HERE, "..", "unity", "Assets", "Tsubaki")
        os.makedirs(ud, exist_ok=True)
        shutil.copy(os.path.join(ed, "tsubaki_cluster.fbx"), os.path.join(ud, "tsubaki_cluster.fbx"))
    if render:
        render_top(out)
    print(f"[tsubaki] W={W:.2f}m D={D:.2f}m objects={len(bpy.data.objects)} clearance_ng={ng} out={out}")


main()
