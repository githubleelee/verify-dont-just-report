import unittest
from datetime import datetime
import pycron


class DOMTestCase(unittest.TestCase):
    def test_dom(self):
        def run(now):
            assert pycron.is_now("* * * * *", now)
            assert pycron.is_now("* * 18 * *", now)
            assert pycron.is_now("* * 1,16,18 * *", now)
            assert pycron.is_now("* * 19 * *", now) is False
            assert pycron.is_now("* * */4 * *", now) is False
            assert pycron.is_now("* * 1,16 * *", now) is False
            assert pycron.is_now("* * 1,16 * *", now) is False
            assert pycron.is_now("* * 1-20 * *", now)
            assert pycron.is_now("* * 20-31 * *", now) is False

        now = datetime(2015, 6, 18, 16, 7)
        run(now)

    def test_dom_step(self):
        assert pycron.is_now("* * */6 * *", datetime(2015, 6, 1, 16, 7))
        assert pycron.is_now("* * */6 * *", datetime(2015, 6, 7, 16, 7))
        assert pycron.is_now("* * */6 * *", datetime(2015, 6, 19, 16, 7))
        assert pycron.is_now("* * */6 * *", datetime(2015, 6, 6, 16, 7)) is False
        assert pycron.is_now("* * 1-31/6 * *", datetime(2015, 6, 7, 16, 7))
