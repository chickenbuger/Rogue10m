"""Build the closed brush-stroke meshes for the Knuckle martial-arts effects."""
from collections import Counter
import math


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
MATERIAL = f"{FOLDER}/M_KnuckleEnergyVolume"
TAG = "Rogue10m.KnuckleWuxiaMeshVersion"
VERSION = "1"
SIDES = 8


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def subtract(a, b):
    return tuple(x - y for x, y in zip(a, b))


def scale(vector, factor):
    return tuple(value * factor for value in vector)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(vector):
    return scale(vector, 1 / math.hypot(*vector))


def current(t, start_x, end_x, phase, twist, reach, width):
    angle = phase + twist * t + 0.18 * math.sin(math.tau * t)
    bulge = math.sin(math.pi * t)
    radius = 8 + reach * bulge ** 0.8
    position = (start_x + (end_x - start_x) * t,
                radius * math.cos(angle), 0.9 * radius * math.sin(angle) + 2 * math.sin(math.tau * t))
    return position, (0, math.cos(angle), math.sin(angle)), width * bulge ** 0.85 * (1.17 - 0.48 * t)


def seal(t, start_angle, sweep, diameter, width):
    angle = math.radians(start_angle + sweep * t)
    bulge = math.sin(math.pi * t)
    radius = 0.5 * diameter * (1 + 0.035 * math.cos(3 * angle) + 0.025 * math.sin(5 * angle))
    position = (14 * (t - 0.21) ** 2 + 3 * math.sin(2 * angle),
                radius * math.cos(angle), 0.95 * radius * math.sin(angle))
    return position, (0, math.cos(angle), math.sin(angle)), width * bulge ** 0.82 * (1.25 - 0.57 * t)


def append_stroke(vertices, faces, uvs, sample, segments, depth_ratio):
    samples = [sample(i / segments) for i in range(segments + 1)]
    start = len(vertices)
    vertices.append(samples[0][0])
    uvs.append((0.0, 0.5))
    for index in range(1, segments):
        point, broad_axis, width = samples[index]
        tangent = unit(subtract(samples[index + 1][0], samples[index - 1][0]))
        depth_axis = unit(cross(tangent, broad_axis))
        width_axis = unit(cross(depth_axis, tangent))
        for side in range(SIDES):
            angle = math.tau * side / SIDES
            ripple = 1 + 0.12 * math.sin(3 * angle + index * 0.65)
            lateral = scale(width_axis, width * ripple * math.cos(angle))
            depth = scale(depth_axis, width * depth_ratio * ripple * math.sin(angle))
            vertices.append(add(point, add(lateral, depth)))
            uvs.append((index / segments, side / SIDES))
    tip = len(vertices)
    vertices.append(samples[-1][0])
    uvs.append((1.0, 0.5))

    for side in range(SIDES):
        next_side = (side + 1) % SIDES
        faces.append((start, start + 1 + next_side, start + 1 + side))
        for ring in range(segments - 2):
            rear = start + 1 + ring * SIDES
            front = rear + SIDES
            faces.extend(((rear + side, rear + next_side, front + side),
                          (rear + next_side, front + next_side, front + side)))
        last = start + 1 + (segments - 2) * SIDES
        faces.append((last + side, last + next_side, tip))


def geometry(strokes):
    vertices, faces, uvs = [], [], []
    for sample, segments, depth_ratio in strokes:
        append_stroke(vertices, faces, uvs, sample, segments, depth_ratio)
    edges = Counter((face[i], face[(i + 1) % 3]) for face in faces for i in range(3))
    if any(count != 1 or edges[(b, a)] != 1 for (a, b), count in edges.items()):
        raise RuntimeError("Brush mesh must be closed and consistently wound")
    normals = [(0.0, 0.0, 0.0) for _ in vertices]
    for face in faces:
        a, b, c = (vertices[index] for index in face)
        normal = cross(subtract(b, a), subtract(c, a))
        if math.hypot(*normal) < 0.001:
            raise RuntimeError("Brush mesh has a degenerate triangle")
        for index in face:
            normals[index] = add(normals[index], normal)
    return vertices, faces, [unit(normal) for normal in normals], uvs


SPECS = (
    ("SM_KnuckleWuxiaCurrent", (
        (lambda t: current(t, -63, 52, -0.35, 2.55, 24, 9.4), 21, 0.34),
        (lambda t: current(t, -54, 32, 2.63, 2.14, 19, 6.0), 17, 0.45),
    )),
    ("SM_KnuckleWuxiaSeal", (
        (lambda t: seal(t, -39, 190, 101, 7.0), 22, 0.47),
        (lambda t: seal(t, 171, 95, 94, 4.6), 13, 0.51),
    )),
)


def verify(mesh, material, vertices, faces):
    if mesh.get_num_triangles(0) != len(faces) or mesh.get_material(0) != material:
        raise RuntimeError(f"Brush topology or material did not round-trip: {mesh.get_path_name()}")
    bounds = mesh.get_bounding_box()
    size = []
    for index, axis in enumerate("xyz"):
        low, high = min(v[index] for v in vertices), max(v[index] for v in vertices)
        if not (math.isclose(getattr(bounds.min, axis), low, abs_tol=0.03)
                and math.isclose(getattr(bounds.max, axis), high, abs_tol=0.03)):
            raise RuntimeError(f"Brush bounds along {axis} differ: {mesh.get_path_name()}")
        size.append(round(high - low, 2))
    return size


def author(unreal, name, strokes, material):
    path = f"{FOLDER}/{name}"
    assets = unreal.EditorAssetLibrary
    vertices, faces, normals, uvs = geometry(strokes)
    if assets.does_asset_exist(path):
        mesh = unreal.load_asset(path)
        if not isinstance(mesh, unreal.StaticMesh) or assets.get_metadata_tag(mesh, TAG) != VERSION:
            raise RuntimeError(f"Unexpected existing asset at {path}")
    else:
        buffers = unreal.GeometryScriptSimpleMeshBuffers()
        buffers.vertices = [unreal.Vector(*value) for value in vertices]
        buffers.normals = [unreal.Vector(*value) for value in normals]
        # The indexed source is outward CCW. GeometryScript uses Unreal native winding.
        buffers.triangles = [unreal.IntVector(a, c, b) for a, b, c in faces]
        buffers.uv0 = [unreal.Vector2D(*value) for value in uvs]
        dynamic = unreal.DynamicMesh()
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic, buffers, 0)
        if dynamic.get_triangle_count() != len(faces):
            raise RuntimeError(f"GeometryScript omitted brush triangles: {path}")
        options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.enable_collision = False
        options.enable_nanite = False
        options.enable_recompute_normals = False
        options.enable_recompute_tangents = False
        mesh, outcome = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dynamic, path, options)
        if outcome != unreal.GeometryScriptOutcomePins.SUCCESS or not mesh:
            raise RuntimeError(f"Cannot create {path}")
        mesh.set_material(0, material)
        verify(mesh, material, vertices, faces)
        assets.set_metadata_tag(mesh, TAG, VERSION)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {path}")
    size = verify(mesh, material, vertices, faces)
    editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if editor.get_simple_collision_count(mesh) != 0:
        raise RuntimeError(f"Brush mesh unexpectedly has simple collision: {path}")
    print(f"RESULT=KNUCKLE_WUXIA_MESH_READY path={mesh.get_path_name()} triangles={len(faces)} size_cm={size}")


def main():
    import unreal

    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Prepare the energy material first: {MATERIAL}")
    for name, strokes in SPECS:
        author(unreal, name, strokes, material)


if __name__ == "__main__":
    main()
