import unittest
from simulator.logic import should_open_garage

class TestGarageLogic(unittest.TestCase):

    def test_authorized_arrival(self):
        self.assertTrue(
            should_open_garage(True, True, False)
        )

    def test_unauthorized_arrival(self):
        self.assertFalse(
            should_open_garage(False, True, False)
        )

    def test_duplicate_arrival(self):
        self.assertFalse(
            should_open_garage(True, False, False)
        )

    def test_already_open(self):
        self.assertFalse(
            should_open_garage(True, True, True)
        )

if __name__ == "__main__":
    unittest.main()