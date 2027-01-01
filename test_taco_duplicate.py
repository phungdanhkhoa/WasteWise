import unittest
from taco_duplicate import mask, box_iou, mask_iou

def area(m):
    return sum(row.bit_count() for row in m.values())

class Geometry(unittest.TestCase):
    def test_overlap(self):
        a,b = [0,0,2,0,2,2,0,2],[1,0,3,0,3,2,1,2]
        self.assertEqual(area(mask([a,b])),6*64)
        self.assertEqual(mask_iou(mask([a]),mask([b])),1/3)
        self.assertEqual(box_iou([0,0,2,2],[1,0,2,2]),1/3)
        self.assertEqual(box_iou([0,0,2,2],[2,0,1,1]),0)

    def test_concave(self):
        self.assertEqual(area(mask([[0,0,3,0,3,3,2,3,2,1,1,1,1,3,0,3]])),7*64)
        with self.assertRaises(ValueError):
            mask([[0,1,2]])
