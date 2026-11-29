import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.killswitch import BudgetExhausted, KillSwitch, Stopped


class KillSwitchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_stop_file_halts_loop(self):
        ks = KillSwitch(self.tmp, max_steps=100)
        open(os.path.join(self.tmp, "STOP"), "w").close()
        with self.assertRaises(Stopped):
            ks.check()

    def test_stop_file_appearing_mid_run(self):
        ks = KillSwitch(self.tmp, max_steps=100)

        def drop_stop():
            time.sleep(0.3)
            open(os.path.join(self.tmp, "STOP"), "w").close()

        threading.Thread(target=drop_stop).start()
        started = time.monotonic()
        with self.assertRaises(Stopped):
            ks.wait(10)  # would sleep 10s if the switch were not watched
        self.assertLess(time.monotonic() - started, 3)

    def test_step_budget(self):
        ks = KillSwitch(self.tmp, max_steps=3)
        for _ in range(3):
            ks.step()
        with self.assertRaises(BudgetExhausted):
            ks.step()

    def test_wall_clock_budget(self):
        ks = KillSwitch(self.tmp, max_steps=100, max_seconds=0.2)
        time.sleep(0.3)
        with self.assertRaises(BudgetExhausted):
            ks.check()

    def test_no_stop_no_raise(self):
        ks = KillSwitch(self.tmp, max_steps=5, max_seconds=60)
        ks.check()
        ks.step()
        ks.wait(0.2)


if __name__ == "__main__":
    unittest.main()
