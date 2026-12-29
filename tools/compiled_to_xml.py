#!/usr/bin/env python3
"""PvZ Mixed Bag .compiled -> XML decoder (PvZ-Portable@4b5f29c Definition.cpp)."""
from __future__ import annotations
import argparse, json, math, struct, zipfile, zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

XOR_KEY, PAK_MAGIC, COOKIE, SENTINEL = 0xF7, 0xBAC04AC0, 0xDEADFED4, -10000.0
TRAIL_FLAGS = {0: "Loops"}
P_FLAGS = {0:"RandomLaunchSpin",1:"AlignLaunchSpin",2:"AlignToPixel",3:"SystemLoops",4:"ParticleLoops",5:"ParticlesDontFollow",6:"RandomStartTime",7:"DieIfOverloaded",8:"Additive",9:"FullScreen",10:"SoftwareOnly",11:"HardwareOnly"}
EM_TYPES = {0:"Circle",1:"Box",2:"BoxPath",3:"CirclePath",4:"CircleEvenSpacing"}
F_TYPES = {1:"Friction",2:"Acceleration",3:"Attractor",4:"MaxVelocity",5:"Velocity",6:"Position",7:"SystemPosition",8:"GroundConstraint",9:"Shake",10:"Circle",11:"Away"}
CURVES = {0:"Constant",1:"Linear",2:"EaseIn",3:"EaseOut",4:"EaseInOut",5:"EaseInOutWeak",6:"FastInOut",7:"FastInOutWeak",8:"WeakFastInOut",9:"Bounce",10:"BounceFastMiddle",11:"BounceSlowMiddle",12:"SinWave",13:"EaseSinWave"}
ALLOWED_EASE = {"EaseInOutWeak","FastInOutWeak","EaseInOut","FastInOut","EaseIn","EaseOut","EaseSinWave","BounceFastMiddle","BounceSlowMiddle","Bounce","SinWave","Linear"}

FIELD_DEF = ("ParticleField", 20, [("FieldType",0x00,"enum",F_TYPES),("x",0x04,"tf",None),("y",0x0C,"tf",None)])
EM_DEF = ("PvzpEmitterDefinition", 0x164, [
 ("Image",0x000,"img",None),("ImageRow",0x008,"i",None),("ImageCol",0x004,"i",None),("ImageFrames",0x00C,"i",None),
 ("Animated",0x010,"i",None),("ParticleFlags",0x014,"fl",P_FLAGS),("EmitterType",0x018,"enum",EM_TYPES),("Name",0x01C,"s",None),
 ("SystemDuration",0x024,"tf",None),("OnDuration",0x020,"s",None),("CrossFadeDuration",0x02C,"tf",None),
 ("SpawnRate",0x034,"tf",None),("SpawnMinActive",0x03C,"tf",None),("SpawnMaxActive",0x044,"tf",None),("SpawnMaxLaunched",0x04C,"tf",None),
 ("EmitterRadius",0x054,"tf",None),("EmitterOffsetX",0x05C,"tf",None),("EmitterOffsetY",0x064,"tf",None),
 ("EmitterBoxX",0x06C,"tf",None),("EmitterBoxY",0x074,"tf",None),("EmitterPath",0x08C,"tf",None),
 ("EmitterSkewX",0x07C,"tf",None),("EmitterSkewY",0x084,"tf",None),("ParticleDuration",0x094,"tf",None),
 ("SystemRed",0x0AC,"tf",None),("SystemGreen",0x0B4,"tf",None),("SystemBlue",0x0BC,"tf",None),("SystemAlpha",0x0C4,"tf",None),("SystemBrightness",0x0CC,"tf",None),
 ("LaunchSpeed",0x09C,"tf",None),("LaunchAngle",0x0A4,"tf",None),
 ("Field",0x0D4,"arr",FIELD_DEF),("SystemField",0x0DC,"arr",FIELD_DEF),
 ("ParticleRed",0x0E4,"tf",None),("ParticleGreen",0x0EC,"tf",None),("ParticleBlue",0x0F4,"tf",None),("ParticleAlpha",0x0FC,"tf",None),("ParticleBrightness",0x104,"tf",None),
 ("ParticleSpinAngle",0x10C,"tf",None),("ParticleSpinSpeed",0x114,"tf",None),("ParticleScale",0x11C,"tf",None),("ParticleStretch",0x124,"tf",None),
 ("CollisionReflect",0x12C,"tf",None),("CollisionSpin",0x134,"tf",None),
 ("ClipTop",0x13C,"tf",None),("ClipBottom",0x144,"tf",None),("ClipLeft",0x14C,"tf",None),("ClipRight",0x154,"tf",None),("AnimationRate",0x15C,"tf",None),
])
PARTICLE_DEF = ("PvzpParticleDefinition", 8, [("Emitter",0x00,"arr",EM_DEF)])
TRAIL_DEF = ("TrailDefinition", 56, [
 ("Image",0x00,"img",None),("MaxPoints",0x04,"i",None),("MinPointDistance",0x08,"f",None),("TrailFlags",0x0C,"fl",TRAIL_FLAGS),
 ("WidthOverLength",0x18,"tf",None),("WidthOverTime",0x20,"tf",None),("AlphaOverLength",0x28,"tf",None),("AlphaOverTime",0x30,"tf",None),
 ("TrailDuration",0x10,"tf",None),
])
REANIM_TF = ("ReanimatorTransform", 0x2C, [
 ("x",0x00,"f",None),("y",0x04,"f",None),("kx",0x08,"f",None),("ky",0x0C,"f",None),("sx",0x10,"f",None),("sy",0x14,"f",None),
 ("f",0x18,"f",None),("a",0x1C,"f",None),("i",0x20,"img",None),("font",0x24,"font",None),("text",0x28,"s",None),
])
REANIM_TR = ("ReanimatorTrack", 12, [("name",0x00,"s",None),("t",0x04,"arr",REANIM_TF)])
REANIM_DEF = ("ReanimatorDefinition", 16, [("track",0x00,"arr",REANIM_TR),("fps",0x08,"f",None)])

def read_pak(p: Path) -> dict[str, bytes]:
    data = p.read_bytes().translate(bytes(i ^ XOR_KEY for i in range(256)))
    magic, ver = struct.unpack_from("<II", data, 0)
    if magic != PAK_MAGIC or ver != 0: raise ValueError(f"bad pak {magic:#x} v{ver}")
    pos, entries = 8, []
    while pos < len(data):
        fl = data[pos]; pos += 1
        if fl & 0x80: break
        nl = data[pos]; pos += 1
        nm = data[pos:pos+nl].decode("utf-8", "replace"); pos += nl
        sz = struct.unpack_from("<I", data, pos)[0]; pos += 12
        entries.append((nm, sz))
    out, cur = {}, pos
    for nm, sz in entries: out[nm.replace("\\","/")] = data[cur:cur+sz]; cur += sz
    if cur != len(data): raise ValueError(f"pak len {cur}!={len(data)}")
    return out

class R:
    def __init__(self, b: bytes): self.b, self.p = b, 0
    def rem(self): return len(self.b) - self.p
    def take(self, n):
        if n < 0 or n > self.rem(): raise EOFError(f"need {n} at {self.p:#x} rem {self.rem()}")
        v = self.b[self.p:self.p+n]; self.p += n; return v
    def i32(self): return struct.unpack("<i", self.take(4))[0]
    def u32(self): return struct.unpack("<I", self.take(4))[0]

def fixup(r: R, dm, raw: bytes, ctx="") -> dict:
    o = {}
    for fn, fo, ft, ex in dm[2]:
        fc = f"{ctx}.{fn}"
        if ft in ("i","enum","fl"): o[fn] = struct.unpack_from("<i", raw, fo)[0]
        elif ft == "f": o[fn] = struct.unpack_from("<f", raw, fo)[0]
        elif ft in ("s","img","font"):
            n = r.i32()
            if n < 0 or n > 65536: raise ValueError(f"{fc}: bad len {n}")
            o[fn] = r.take(n).decode("utf-8", "replace") if n else ""
        elif ft == "tf":
            c = r.i32()
            if c < 0 or c > 10000: raise ValueError(f"{fc}: bad track {c}")
            nb = r.take(c * 20) if c else b""
            o[fn] = [struct.unpack_from("<fffii", nb, i * 20) for i in range(c)]
        elif ft == "arr":
            _, c = struct.unpack_from("<Ii", raw, fo)
            sn, ss, _ = ex
            es = r.i32()
            if es != ss: raise ValueError(f"{fc}: {es}!={ss} ({sn})")
            if c < 0 or c > 100000: raise ValueError(f"{fc}: bad cnt {c}")
            bk = r.take(ss * c) if c else b""
            o[fn] = [fixup(r, ex, bk[i*ss:(i+1)*ss], f"{fc}[{i}]") for i in range(c)]
    return o

def decode(blob: bytes, dm, label: str):
    ck, usz = struct.unpack_from("<II", blob, 0)
    if ck != COOKIE: raise ValueError(f"{label}: cookie {ck:#x}")
    dec = zlib.decompress(blob[8:])
    if len(dec) != usz: raise ValueError(f"{label}: size {len(dec)}!={usz}")
    r = R(dec); h = r.u32(); o = fixup(r, dm, r.take(dm[1]), label)
    if r.rem(): raise ValueError(f"{label}: {r.rem()} trailing")
    return h, o

def ff(v: float) -> str:
    if not math.isfinite(v): raise ValueError(f"non-finite {v}")
    s = f"{v:.7g}"
    return "0" if s == "-0" else s

def ftr(nodes) -> str:
    parts, n = [], len(nodes)
    for i, (t, lo, hi, cv, ds) in enumerate(nodes):
        if ds not in CURVES or cv not in CURVES: raise ValueError(f"bad curve/dist {cv}/{ds}")
        if math.isclose(lo, hi, rel_tol=0.0, abs_tol=1e-7): val, is_r = ff(lo), False
        elif ds != 1:
            dn = CURVES[ds]
            if dn not in ALLOWED_EASE: raise ValueError(f"bad dist {dn}")
            val, is_r = f"[{ff(lo)} {dn} {ff(hi)}]", True
        else: val, is_r = f"[{ff(lo)} {ff(hi)}]", True
        parts.append(f"{val},{ff(t * 100.0)}")
        if i < n - 1 and cv != 1:
            cn = CURVES[cv]
            if cn not in ALLOWED_EASE: raise ValueError(f"bad curve {cn}")
            if is_r: raise ValueError(f"curve {cn} after range")
            parts.append(cn)
    return " ".join(parts)

def ser_reanim(o):
    ls = [f"<fps>{ff(o['fps'])}</fps>"]
    for tr in o["track"]:
        ls += ["<track>", f"<name>{escape(tr['name'])}</name>"]
        for tf in tr["t"]:
            b = [f"<{k}>{ff(tf[k])}</{k}>" for k in ("x","y","kx","ky","sx","sy","f","a") if tf[k] != SENTINEL]
            b += [f"<{k}>{escape(tf[k])}</{k}>" for k in ("i","font","text") if tf[k]]
            ls.append("<t>" + "".join(b) + "</t>")
        ls.append("</track>")
    return "\n".join(ls) + "\n"

def ser_fields(tag, fs):
    out = []
    for f in fs:
        fn = F_TYPES.get(f["FieldType"])
        if fn is None: raise ValueError(f"bad FieldType {f['FieldType']}")
        out += [f"  <{tag}>", f"    <FieldType>{fn}</FieldType>"]
        if f["x"]: out.append(f"    <x>{ftr(f['x'])}</x>")
        if f["y"]: out.append(f"    <y>{ftr(f['y'])}</y>")
        out.append(f"  </{tag}>")
    return out

def ser_particle(o):
    skip = {"Image","ImageRow","ImageCol","ImageFrames","Animated","ParticleFlags","EmitterType","Name","OnDuration","Field","SystemField"}
    ls = []
    for em in o["Emitter"]:
        ls.append("<Emitter>")
        if em["Image"]: ls.append(f"  <Image>{escape(em['Image'])}</Image>")
        if em["ImageCol"]: ls.append(f"  <ImageCol>{em['ImageCol']}</ImageCol>")
        if em["ImageRow"]: ls.append(f"  <ImageRow>{em['ImageRow']}</ImageRow>")
        if em["ImageFrames"] != 1: ls.append(f"  <ImageFrames>{em['ImageFrames']}</ImageFrames>")
        if em["Animated"]: ls.append(f"  <Animated>{em['Animated']}</Animated>")
        if em["EmitterType"] != 1: ls.append(f"  <EmitterType>{EM_TYPES[em['EmitterType']]}</EmitterType>")
        for bit, sym in P_FLAGS.items():
            if em["ParticleFlags"] & (1 << bit): ls.append(f"  <{sym}>1</{sym}>")
        if em["Name"]: ls.append(f"  <Name>{escape(em['Name'])}</Name>")
        if em["OnDuration"]: ls.append(f"  <OnDuration>{escape(em['OnDuration'])}</OnDuration>")
        for k, v in em.items():
            if k not in skip and v: ls.append(f"  <{k}>{ftr(v)}</{k}>")
        ls += ser_fields("Field", em["Field"]) + ser_fields("SystemField", em["SystemField"]) + ["</Emitter>"]
    return "\n".join(ls) + "\n"

def ser_trail(o):
    ls = [f"<Image>{escape(o['Image'])}</Image>"] if o["Image"] else []
    ls += [f"<MaxPoints>{o['MaxPoints']}</MaxPoints>", f"<MinPointDistance>{ff(o['MinPointDistance'])}</MinPointDistance>"]
    for bit, sym in TRAIL_FLAGS.items():
        if o["TrailFlags"] & (1 << bit): ls.append(f"<{sym}>1</{sym}>")
    for k in ("TrailDuration","WidthOverLength","WidthOverTime","AlphaOverLength","AlphaOverTime"):
        if o[k]: ls.append(f"<{k}>{ftr(o[k])}</{k}>")
    return "\n".join(ls) + "\n"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pak", type=Path)
    ap.add_argument("--base-fallback", type=Path)
    ap.add_argument("--out-zip", type=Path)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args()
    pak = read_pak(args.pak)
    res_ids = set()
    res_xml = pak.get("properties/resources.xml", b"").decode("utf-8", "replace")
    if res_xml:
        for grp in ET.fromstring(res_xml).findall("Resources"):
            pfx = ""
            for el in grp:
                if el.tag == "SetDefaults": pfx = el.attrib.get("idprefix", "")
                elif el.tag in ("Image","Font","Sound") and "id" in el.attrib: res_ids.add(pfx + el.attrib["id"])
    files, imgs, fonts = {}, set(), set()
    counts, hashes, nl_dist = {"reanim":0,"particle":0,"trail":0}, {"reanim":set(),"particle":set(),"trail":set()}, 0
    for p in sorted(k for k in pak if k.lower().endswith(".compiled")):
        low, rel = p.lower(), p[len("compiled/"):-len(".compiled")]
        if low.endswith(".reanim.compiled"):
            h, o = decode(pak[p], REANIM_DEF, p); txt = ser_reanim(o)
            counts["reanim"] += 1; hashes["reanim"].add(f"0x{h:08X}")
            for tr in o["track"]:
                for tf in tr["t"]:
                    if tf["i"]: imgs.add(tf["i"])
                    if tf["font"]: fonts.add(tf["font"])
        elif low.endswith(".xml.compiled"):
            h, o = decode(pak[p], PARTICLE_DEF, p)
            for em in o["Emitter"]:
                for k, v in em.items():
                    if isinstance(v, list) and k not in ("Field","SystemField"): nl_dist += sum(1 for n in v if n[4] != 1)
                for f in em["Field"] + em["SystemField"]: nl_dist += sum(1 for n in f["x"] + f["y"] if n[4] != 1)
                if em["Image"]: imgs.add(em["Image"])
            txt = ser_particle(o); counts["particle"] += 1; hashes["particle"].add(f"0x{h:08X}")
        elif low.endswith(".trail.compiled"):
            h, o = decode(pak[p], TRAIL_DEF, p); txt = ser_trail(o)
            if o["Image"]: imgs.add(o["Image"])
            counts["trail"] += 1; hashes["trail"].add(f"0x{h:08X}")
        else: raise ValueError(p)
        ET.fromstring(f"<root>{txt}</root>")
        files[rel] = txt.encode("utf-8")
    carried = []
    if args.base_fallback and args.base_fallback.is_file():
        lk = {k.lower() for k in files}
        with zipfile.ZipFile(args.base_fallback) as zf:
            for nm in sorted(zf.namelist()):
                if not nm.endswith("/") and nm.lower() not in lk:
                    files[nm] = zf.read(nm); carried.append(nm)
    ru = {x.upper() for x in res_ids}
    rep = {
        "counts": counts, "total_decoded": sum(counts.values()),
        "hashes": {k: sorted(v) for k, v in hashes.items()},
        "non_linear_dist_nodes_preserved": nl_dist,
        "carried_from_base_fallback": carried, "output_entries": len(files),
        "referenced_images": len(imgs), "referenced_fonts": len(fonts),
        "missing_images_in_resources_xml": sorted(x for x in imgs if x.upper() not in ru),
        "missing_fonts_in_resources_xml": sorted(x for x in fonts if x.upper() not in ru),
    }
    if args.out_zip:
        args.out_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(args.out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zo:
            for k in sorted(files): zo.writestr(k, files[k])
    out = json.dumps(rep, ensure_ascii=False, indent=2)
    print(out)
    if args.report: args.report.write_text(out, encoding="utf-8")

if __name__ == "__main__": main()
