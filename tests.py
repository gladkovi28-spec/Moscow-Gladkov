class TestFlame(unittest.TestCase):
    def test_no_flame_below_three(self):
        self.assertIsNone(stats.flame_color(0))
        self.assertIsNone(stats.flame_color(2))

    def test_flame_tiers(self):
        self.assertEqual(stats.flame_color(3), "#fbbf24")
        self.assertEqual(stats.flame_color(5), "#f97316")
        self.assertEqual(stats.flame_color(15), "#ef4444")
        self.assertEqual(stats.flame_color(100), "#a855f7")
        self.assertEqual(stats.flame_color(999), "#a855f7")
