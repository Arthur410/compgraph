from pathlib import Path

import numpy as np


MAX_FILE_SIZE = 16 * 1024 * 1024
MAX_TRIANGLES = 100_000


def _index(text, size):
    value = int(text)
    index = value - 1 if value > 0 else size + value
    if value == 0 or not 0 <= index < size:
        raise ValueError("индекс OBJ вне диапазона")
    return index


def parse_obj(lines):
    vertices, normals, triangles = [], [], []
    for number, line in enumerate(lines, 1):
        fields = line.partition("#")[0].split()
        if not fields:
            continue
        tag, *values = fields
        try:
            if tag in {"v", "vn"}:
                vector = tuple(map(float, values[:3]))
                if len(vector) != 3 or not np.isfinite(vector).all():
                    raise ValueError("ожидались три конечные координаты")
                (vertices if tag == "v" else normals).append(vector)
            elif tag == "f":
                if len(values) < 3 or len(triangles) + len(values) - 2 > MAX_TRIANGLES:
                    raise ValueError("некорректное количество треугольников")
                face = []
                for value in values:
                    parts = value.split("/")
                    if len(parts) > 3:
                        raise ValueError("неподдерживаемый формат индекса")
                    vertex = _index(parts[0], len(vertices))
                    normal = _index(parts[2], len(normals)) if len(parts) == 3 and parts[2] else -1
                    face.append((vertex, normal))
                for i in range(1, len(face) - 1):
                    triangles.append((face[0], face[i], face[i + 1]))
        except ValueError as error:
            raise ValueError(f"Строка {number}: {error}") from error

    if not triangles:
        raise ValueError("В OBJ нет граней")

    indices = np.asarray(triangles)
    coordinates = np.asarray(vertices, dtype=np.float64)[indices[:, :, 0]]
    scale = np.max(np.abs(coordinates))
    if scale == 0:
        raise ValueError("Вырожденная геометрия")
    coordinates /= scale
    lower = coordinates.min(axis=(0, 1))
    upper = coordinates.max(axis=(0, 1))
    extent = np.max(upper - lower)
    if extent == 0:
        raise ValueError("Вырожденная геометрия")
    coordinates = (coordinates - (lower + upper) / 2) / extent

    edges = coordinates[:, 1:] - coordinates[:, :1]
    face_normals, valid = _unit(np.cross(edges[:, 0], edges[:, 1]))
    if not valid.any():
        raise ValueError("В OBJ нет невырожденных граней")
    coordinates, indices = coordinates[valid], indices[valid]
    face_normals = face_normals[valid]
    normal_values = np.repeat(face_normals[:, None, :], 3, axis=1)
    explicit = indices[:, :, 1] >= 0
    if explicit.any():
        mesh_normals = np.asarray(normals, dtype=np.float64)[indices[:, :, 1][explicit]]
        scales = np.max(np.abs(mesh_normals), axis=1, keepdims=True)
        mesh_normals /= np.where(scales > 0, scales, 1)
        unit, nonzero = _unit(mesh_normals)
        normal_values[explicit] = np.where(nonzero[:, None], unit, normal_values[explicit])

    return np.ascontiguousarray(np.stack((normal_values, coordinates), axis=2), dtype=np.float32)


def _unit(vectors):
    lengths = np.linalg.norm(vectors, axis=-1, keepdims=True)
    valid = (lengths > 0) & np.isfinite(lengths)
    return vectors / np.where(valid, lengths, 1), valid[..., 0]


def load_obj(path):
    with Path(path).open("rb") as stream:
        data = stream.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise ValueError("Файл OBJ превышает 16 МБ")
    return parse_obj(data.decode("utf-8-sig").splitlines())


def subdivide(mesh):
    if len(mesh) * 4 > MAX_TRIANGLES:
        raise ValueError("Достигнут предел детализации")

    first, second, third = np.moveaxis(mesh, 1, 0)

    # Найдем середины сторон треугольника.
    def midpoint(left, right):
        center = (left + right) / 2
        normals, valid = _unit(center[:, 0])
        center[:, 0] = np.where(valid[:, None], normals, left[:, 0])
        return center

    ab, bc, ca = midpoint(first, second), midpoint(second, third), midpoint(third, first)
    # Добавим новые треугольники.
    faces = [(first, ab, ca), (ab, second, bc), (ca, bc, third), (ab, bc, ca)]
    return np.ascontiguousarray(np.stack([np.stack(face, axis=1) for face in faces], axis=1).reshape(-1, 3, 2, 3))
