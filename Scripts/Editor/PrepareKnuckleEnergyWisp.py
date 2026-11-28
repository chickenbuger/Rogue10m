"""Build the tapered, local +X Knuckle energy mesh in Unreal Editor."""
from collections import Counter
import math


PACKAGE = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/SM_KnuckleEnergyWisp"
MATERIAL = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/M_KnuckleEnergyVolume"
TAG = "Rogue10m.KnuckleEnergyWispVersion"
VERSION = "1"
SIDES = 10


def geometry():
    # x, center y/z, radius y/z, angular offset. The slender rear curves across
    # the wider head and the changing lobe phase breaks the circular silhouette.
    rings = (
        (-40, -2.4, 1.8, 1.0, 0.8, 0.45),
        (-31, -1.3, 0.3, 2.0, 1.5, 0.35),
        (-21, 0.4, -1.0, 3.8, 2.8, 0.22),
        (-11, 1.6, -0.7, 5.1, 4.3, 0.12),
        (-2, 1.0, 0.4, 7.0, 6.2, 0.00),
        (5, 0.0, 0.8, 6.7, 5.6, -0.11),
        (10, -0.6, 0.4, 3.2, 2.8, -0.19),
    )
    vertices = [(-46.0, -3.0, 2.5)]
    for x, y, z, ry, rz, phase in rings:
        for index in range(SIDES):
            angle = math.tau * index / SIDES + phase
            lobe = 1.0 + 0.16 * math.cos(3 * angle + x * 0.075) + 0.07 * math.sin(2 * angle - x * 0.05)
            vertices.append((x, y + ry * lobe * math.cos(angle), z + rz * lobe * math.sin(angle)))
    tip = len(vertices)
    vertices.append((12.0, -0.8, 0.1))

    faces = []
    for index in range(SIDES):
        next_index = (index + 1) % SIDES
        faces.append((0, 1 + next_index, 1 + index))
        for ring in range(len(rings) - 1):
            rear = 1 + ring * SIDES
            front = rear + SIDES
            faces.extend(((rear + index, rear + next_index, front + index),
                          (rear + next_index, front + next_index, front + index)))
        last_ring = 1 + (len(rings) - 1) * SIDES
        faces.append((last_ring + index, last_ring + next_index, tip))

    # The authoring faces use outward mathematical winding. Unreal's native mesh
    # uses the reversed face ordering; GeometryScript receives that ordering below.
    edges = Counter(tuple(sorted((face[index], face[(index + 1) % 3])))
                    for face in faces for index in range(3))
    if set(edges.values()) != {2}:
        raise RuntimeError("The wisp geometry is not a closed mesh")
    normals = [[0.0, 0.0, 0.0] for _ in vertices]
    for face in faces:
        a, b, c = (vertices[index] for index in face)
        ux, uy, uz = (b[i] - a[i] for i in range(3))
        vx, vy, vz = (c[i] - a[i] for i in range(3))
        area_normal = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        for vertex in face:
            for axis, value in enumerate(area_normal):
                normals[vertex][axis] += value
    normals = [tuple(value / math.hypot(*normal) for value in normal) for normal in normals]
    return vertices, faces, normals


def verify(unreal, mesh, material, faces):
    if mesh.get_num_triangles(0) != len(faces) or mesh.get_material(0) != material:
        raise RuntimeError("Wisp mesh topology or material did not round-trip")
    bounds = mesh.get_bounding_box()
    if (not math.isclose(bounds.min.x, -46.0, abs_tol=0.01)
            or not math.isclose(bounds.max.x, 12.0, abs_tol=0.01)
            or not 11.0 <= bounds.max.y - bounds.min.y <= 17.0
            or not 10.0 <= bounds.max.z - bounds.min.z <= 16.0):
        raise RuntimeError(f"Wisp is not stretched along local +X: {bounds}")
    editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if editor.get_simple_collision_count(mesh) != 0:
        raise RuntimeError("Wisp unexpectedly has simple collision")
    return bounds


def main():
    import unreal

    assets = unreal.EditorAssetLibrary
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Prepare the energy material first: {MATERIAL}")
    vertices, faces, normals = geometry()
    if assets.does_asset_exist(PACKAGE):
        mesh = unreal.load_asset(PACKAGE)
        if not isinstance(mesh, unreal.StaticMesh) or assets.get_metadata_tag(mesh, TAG) != VERSION:
            raise RuntimeError(f"Unexpected asset at {PACKAGE}")
    else:
        buffers = unreal.GeometryScriptSimpleMeshBuffers()
        buffers.vertices = [unreal.Vector(*v) for v in vertices]
        buffers.normals = [unreal.Vector(*v) for v in normals]
        buffers.triangles = [unreal.IntVector(a, c, b) for a, b, c in faces]
        buffers.uv0 = [unreal.Vector2D((x + 46) / 58, (y + 10) / 20) for x, y, _ in vertices]
        dynamic_mesh = unreal.DynamicMesh()
        unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(dynamic_mesh, buffers, 0)
        if dynamic_mesh.get_triangle_count() != len(faces):
            raise RuntimeError("GeometryScript omitted wisp triangles")

        options = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
        options.enable_collision = False
        options.enable_nanite = False
        options.enable_recompute_normals = False
        options.enable_recompute_tangents = False
        mesh, outcome = unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
            dynamic_mesh, PACKAGE, options)
        if outcome != unreal.GeometryScriptOutcomePins.SUCCESS or not mesh:
            raise RuntimeError(f"Cannot create {PACKAGE}")
        mesh.set_material(0, material)
        verify(unreal, mesh, material, faces)
        assets.set_metadata_tag(mesh, TAG, VERSION)
        if not assets.save_loaded_asset(mesh, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {PACKAGE}")

    bounds = verify(unreal, mesh, material, faces)
    print(f"RESULT=KNUCKLE_ENERGY_WISP_READY path={mesh.get_path_name()} triangles={len(faces)} "
          f"bounds_min_cm=({bounds.min.x:.2f},{bounds.min.y:.2f},{bounds.min.z:.2f}) "
          f"bounds_max_cm=({bounds.max.x:.2f},{bounds.max.y:.2f},{bounds.max.z:.2f})")


if __name__ == "__main__":
    main()
