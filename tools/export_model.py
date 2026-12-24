"""Build an animated glTF 2.0 prop from the film's meshes and joint transforms."""
from pathlib import Path
import json
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "film"))
import film

CLIPS = {
    "Dormant": (0, 3.7),
    "Wake": (3.7, 6.88),
    "Invite": (6.88, 10.82),
    "OfferHand": (10.82, 14.0),
    "Step": (14.0, 16.8),
    "Bow": (16.8, 19.1),
    "Leap": (19.1, 20.0),
    "YourTurn": (21.32, 23.55),
    "Curtsy": (23.55, 25.8),
    "Turn": (25.8, 28.35),
    "Again": (28.35, 29.60),
    "Stomp": (29.6, 31.32),
    "Break": (31.32, 36.55),
    "Chase": (36.55, 39.8),
    "Remorse": (41, 50.4),
}


def quat(r):
    # The dominant eigenvector stays well-conditioned across the half-turn.
    x, y, z = r
    k = [[x[0]-y[1]-z[2], 0, 0, 0],
         [y[0]+x[1], y[1]-x[0]-z[2], 0, 0],
         [z[0]+x[2], z[1]+y[2], z[2]-x[0]-y[1], 0],
         [z[1]-y[2], x[2]-z[0], y[0]-x[1], np.trace(r)]]
    return np.linalg.eigh(k)[1][:, -1]


doc = dict(asset=dict(version="2.0", generator="Clockwork Theatre"),
           scene=0, scenes=[dict(nodes=[0])], nodes=[dict(name="Rosalie", children=[])],
           meshes=[], bufferViews=[], accessors=[], animations=[], materials=[])
data = bytearray()


def add(seq, value):
    doc[seq].append(value)
    return len(doc[seq])-1


def accessor(values, kind, integer=False, bounds=False):
    ary = np.asarray(values, dtype="<u4" if integer else "<f4")
    assert np.isfinite(ary).all()
    view = add("bufferViews", dict(buffer=0, byteOffset=len(data), byteLength=ary.nbytes))
    data.extend(ary.tobytes())
    record = dict(bufferView=view, componentType=5125 if integer else 5126,
                  count=len(ary), type=kind)
    if bounds:
        record["min"] = np.atleast_1d(ary.min(axis=0)).tolist()
        record["max"] = np.atleast_1d(ary.max(axis=0)).tolist()
    return add("accessors", record)


def pose(t):
    transforms, *_, root = film.animate(t)
    result = {}
    for name in parts:
        matrix = transforms[name]
        pos = matrix[:3, 3] - root
        scale = np.linalg.norm(matrix[:3, :3], axis=0)
        rotation = quat(matrix[:3, :3] / scale)
        result[name] = (pos, rotation, scale)
    return result


def meshes():
    vertices = np.vstack(film.S.v)
    faces = np.concatenate(film.S.i).reshape(-1, 3)
    types = vertices[:, 9]
    material = np.where(types == 2, 1, np.where((types == 4)|(types == 5), 2, 0))
    for title, metal, rough in [("Glaze", 0, .32), ("Brass", .72, .34), ("Textile", 0, .68)]:
        add("materials", dict(name=title, doubleSided=True,
                              pbrMetallicRoughness=dict(metallicFactor=metal, roughnessFactor=rough)))
    default = pose(6.8)
    for name, joint in parts.items():
        selected = faces[vertices[faces[:, 0], 10] == joint]
        primitives = []
        for mat in np.unique(material[selected[:, 0]]):
            group = selected[material[selected[:, 0]] == mat]
            idx, indices = np.unique(group.ravel(), return_inverse=True)
            verts = vertices[idx]
            pos, normals, color = verts[:, :3], verts[:, 3:6].copy(), verts[:, 6:9].copy()
            lengths = np.linalg.norm(normals, axis=1)
            normals[lengths < .001] = [0, 1, 0]
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            # Preserve painted cheeks when the custom shader is absent.
            mask = verts[:, 9] == 10
            blush = .91*np.exp(-((abs(pos[mask, 0])-.102)/.033)**2-((pos[mask, 1]+.063)/.026)**2)
            color[mask] += blush[:, None]*(np.array([.87, .16, .12])-color[mask])
            tri = indices.reshape(-1, 3)
            x, y, z = pos[tri].transpose(1, 0, 2)
            normal = np.cross(y-x, z-x)
            valid = np.linalg.norm(normal, axis=1) > 1e-12
            backwards = (normal*normals[tri].mean(axis=1)).sum(axis=1) < 0
            tri[backwards] = tri[backwards, ::-1]
            attr = dict(POSITION=accessor(pos, "VEC3", bounds=True),
                        NORMAL=accessor(normals, "VEC3"),
                        COLOR_0=accessor(np.clip(color, 0, 1), "VEC3"))
            primitives.append(dict(attributes=attr, material=int(mat),
                                   indices=accessor(tri[valid].ravel(), "SCALAR", True)))
        mesh = add("meshes", dict(name=name, primitives=primitives))
        p, q, s = default[name]
        node = add("nodes", dict(name=name, mesh=mesh, translation=p.tolist(),
                                 rotation=q.tolist(), scale=s.tolist()))
        doc["nodes"][0]["children"].append(node)


def animation(label, start, end):
    times = np.linspace(start, end, 1+round((end-start)*30))
    frames = [pose(t) for t in times]
    clock = accessor(times-start, "SCALAR", bounds=True)
    tracks, channels = [], []
    for node, name in enumerate(parts, 1):
        for i, path in enumerate(("translation", "rotation", "scale")):
            if i == 2 and name != "skirt":
                continue
            samples = np.array([frame[name][i] for frame in frames])
            if i == 1:
                for j in range(1, len(samples)):
                    if samples[j] @ samples[j-1] < 0:
                        samples[j] *= -1
            channels.append(dict(sampler=len(tracks), target=dict(node=node, path=path)))
            tracks.append(dict(input=clock, output=accessor(samples, "VEC4" if i==1 else "VEC3")))
    add("animations", dict(name=label, channels=channels, samplers=tracks))


if __name__ == "__main__":
    film.face()
    film.body()
    parts = {k: v for k, v in film.S.joints.items() if k != "room"}
    meshes()
    for label, (a, b) in CLIPS.items():
        animation(label, a, b)
    doc["buffers"] = [dict(byteLength=len(data))]
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" "*(-len(meta) % 4)
    target = ROOT / "game/models/rosalie.glb"
    with target.open("wb") as f:
        f.write(struct.pack("<4s4I", b"glTF", 2, 28+len(data)+len(meta), len(meta), 0x4E4F534A))
        f.write(meta)
        f.write(struct.pack("<II", len(data), 0x004E4942))
        f.write(data)
    print(target.name, len(parts), "parts,", len(CLIPS), "clips,", target.stat().st_size, "bytes")
