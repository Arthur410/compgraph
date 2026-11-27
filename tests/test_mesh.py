import unittest

import numpy as np

from mesh import parse_obj, subdivide


class MeshTest(unittest.TestCase):
    def test_reads_relative_indices_and_triangulates_a_quad(self):
        mesh = parse_obj([
            'v 0 0 0', 'v 2 0 0', 'v 2 2 0', 'v 0 2 0',
            'f -4 -3 -2 -1 # квадрат',
        ])
        self.assertEqual(mesh.shape, (2, 3, 2, 3))
        self.assertTrue(mesh.flags.c_contiguous)
        np.testing.assert_allclose(mesh[:, :, 0, 2], 1)
        np.testing.assert_allclose(mesh[:, :, 1].min(axis=(0, 1)), [-0.5, -0.5, 0])

    def test_uses_explicit_normals_when_present(self):
        mesh = parse_obj([
            'v 0 0 0', 'v 1 0 0', 'v 0 1 0', 'vn 0 8 0', 'vt 0 0',
            'f 1/1/-1 2//1 3/1',
        ])
        np.testing.assert_allclose(mesh[0, :, 0], [[0, 1, 0], [0, 1, 0], [0, 0, 1]])

    def test_rejects_an_obj_without_faces_or_usable_geometry(self):
        with self.assertRaises(ValueError):
            parse_obj(['v 0 0 0'])
        with self.assertRaises(ValueError):
            parse_obj(['v 1 1 1', 'f 1 1 1'])

    def test_subdivision_keeps_winding_and_creates_four_triangles(self):
        mesh = parse_obj(['v 0 0 0', 'v 2 0 0', 'v 0 2 0', 'f 1 2 3'])
        detailed = subdivide(mesh)
        self.assertEqual(detailed.shape, (4, 3, 2, 3))
        points = detailed[:, :, 1]
        normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
        np.testing.assert_allclose(normals[:, 2], 0.25)


if __name__ == '__main__':
    unittest.main()
