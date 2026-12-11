from datetime import datetime
import unittest
import pycron


class MonthTestCase(unittest.TestCase):
    def test_parser(self):
        def run(now):
            assert pycron.is_now("* * * * *", now)
            assert pycron.is_now("* * * 6 *", now)
            assert pycron.is_now("* * * 1,4,6,12 *", now)
            assert pycron.is_now("* * * 5 *", now) is False
            assert pycron.is_now("* * * 1,4,12 *", now) is False
            assert pycron.MONTH_CHOICES[now.month - 1][1] == "June"
            assert pycron.is_now("* * * 5-8 *", now)
            assert pycron.is_now("* * * 8-10 *", now) is False

        now = datetime(2015, 6, 18, 16, 7)
        run(now)

    def test_month_step(self):
        assert pycron.is_now("* * * */3 *", datetime(2015, 1, 18, 16, 7))
        assert pycron.is_now("* * * */3 *", datetime(2015, 4, 18, 16, 7))
        assert pycron.is_now("* * * */3 *", datetime(2015, 7, 18, 16, 7))
        assert pycron.is_now("* * * */3 *", datetime(2015, 6, 18, 16, 7)) is False
        assert pycron.is_now("* * * 1-12/3 *", datetime(2015, 4, 18, 16, 7))
