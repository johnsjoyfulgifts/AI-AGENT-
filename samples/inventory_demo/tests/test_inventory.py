import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from inventory import Inventory

class T(unittest.TestCase):
    def setUp(self):
        self.i = Inventory(); self.i.add("A1", "Bolt", 10, 2.5); self.i.add("B2", "Nut", 3, 1.0)
    def test_get(self): self.assertEqual(self.i.get("A1"), ("A1", "Bolt", 10, 2.5))
    def test_adjust(self): self.i.adjust("A1", -4); self.assertEqual(self.i.get("A1")[2], 6)
    def test_no_negative_stock(self):
        with self.assertRaises(ValueError): self.i.adjust("B2", -4)
        self.assertEqual(self.i.get("B2")[2], 3)
    def test_unknown_sku(self):
        with self.assertRaises(ValueError): self.i.adjust("ZZ", 1)
    def test_low_stock(self): self.assertEqual(self.i.low_stock(5), [("B2", "Nut", 3)])
    def test_total(self): self.assertEqual(self.i.total_value(), 28.0)
    def test_sql_injection_safe(self):
        self.i.add("x'; DROP TABLE items;--", "evil", 1, 1)
        self.assertEqual(self.i.get("A1")[1], "Bolt")
    def test_validation(self):
        with self.assertRaises(ValueError): self.i.add("", "n", 1, 1)
if __name__ == "__main__": unittest.main()
