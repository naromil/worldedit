"""The battery guard (qcpower.py, qcshorts --on-battery), on a faked /sys/class/power_supply."""
import argparse
import os
import stat
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qcpower                                                      # noqa: E402
import qcshorts                                                     # noqa: E402


def supply(root, name, **files):
    d = os.path.join(root, name)
    os.makedirs(d, exist_ok=True)
    for k, v in files.items():
        with open(os.path.join(d, k), "w") as f:
            f.write(v + "\n")


class Power(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_no_power_supply_info_counts_as_ac(self):
        self.assertFalse(qcpower.on_battery(self.root))
        self.assertFalse(qcpower.on_battery(os.path.join(self.root, "missing")))

    def test_laptop_plugged_in_and_charging_is_ac(self):
        supply(self.root, "AC", type="Mains", online="1")
        supply(self.root, "BAT0", type="Battery", status="Charging")
        self.assertFalse(qcpower.on_battery(self.root))

    def test_charger_pulled_is_battery(self):
        supply(self.root, "AC", type="Mains", online="0")
        supply(self.root, "BAT0", type="Battery", status="Discharging")
        self.assertTrue(qcpower.on_battery(self.root))

    def test_a_discharging_battery_alone_is_battery(self):
        supply(self.root, "BAT1", type="Battery", status="Discharging")
        self.assertTrue(qcpower.on_battery(self.root))

    def test_full_battery_on_usb_c_is_ac(self):
        supply(self.root, "ucsi-source-psy-USBC000:001", type="USB", online="1")
        supply(self.root, "BAT0", type="Battery", status="Full")
        self.assertFalse(qcpower.on_battery(self.root))

    def test_mains_offline_with_unknown_battery_status_is_battery(self):
        supply(self.root, "ADP1", type="Mains", online="0")
        self.assertTrue(qcpower.on_battery(self.root))

    def test_a_wireless_mouse_battery_alone_does_not_count(self):
        supply(self.root, "hidpp_battery_0", type="Battery", status="Discharging", scope="Device")
        self.assertFalse(qcpower.on_battery(self.root))
        supply(self.root, "AC", type="Mains", online="1")
        self.assertFalse(qcpower.on_battery(self.root))

    def test_watch_creates_the_stop_file_once_the_charger_is_pulled(self):
        supply(self.root, "AC", type="Mains", online="1")
        stop = os.path.join(self.root, "stop")
        with qcpower.Watch(stop, self.root, interval=0.02) as w:
            time.sleep(0.1)
            self.assertFalse(os.path.exists(stop))
            supply(self.root, "AC", type="Mains", online="0")
            for _ in range(100):
                if os.path.exists(stop):
                    break
                time.sleep(0.02)
            self.assertTrue(os.path.exists(stop))
        self.assertTrue(w.tripped)
        self.assertFalse(os.path.exists(stop))            # cleaned up for the next run


class Shorts(unittest.TestCase):
    """qcshorts.refuse_on_battery and run_blender, with a fake `blender` that renders like
    bl_render.py: a frame at a time, stopping before the next one once QC_STOP_FILE exists."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "power_supply")
        supply(self.root, "AC", type="Mains", online="1")
        supply(self.root, "BAT0", type="Battery", status="Charging")
        self.bin = os.path.join(self.tmp.name, "bin")
        os.makedirs(self.bin)
        self.frames = os.path.join(self.tmp.name, "frames")
        os.makedirs(self.frames)
        fake = os.path.join(self.bin, "blender")
        with open(fake, "w") as f:
            f.write(textwrap.dedent(f"""\
                #!{sys.executable}
                import os, sys, time
                stop = os.environ.get("QC_STOP_FILE")
                for n in range(200):
                    path = os.path.join({self.frames!r}, f"{{n:04d}}.png")
                    if os.path.exists(path):
                        continue
                    if stop and os.path.exists(stop):
                        print("[qcfilm] stopped on battery", flush=True)
                        sys.exit(0)
                    time.sleep(0.01)
                    open(path, "w").close()
                    print(f"[qcfilm] frame {{n + 1}}/200", flush=True)
                """))
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        self.plan = os.path.join(self.tmp.name, "plan.json")
        self.log = os.path.join(self.tmp.name, "blender.log")
        self.env = mock.patch.dict(os.environ, {"PATH": self.bin + os.pathsep + os.environ["PATH"]})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_a_render_does_not_start_on_battery_unless_asked(self):
        supply(self.root, "AC", type="Mains", online="0")
        supply(self.root, "BAT0", type="Battery", status="Discharging")
        with self.assertRaises(SystemExit) as e:
            qcshorts.refuse_on_battery(argparse.Namespace(on_battery=False), self.root)
        self.assertIn("--on-battery", str(e.exception.code))
        qcshorts.refuse_on_battery(argparse.Namespace(on_battery=True), self.root)    # no exit

    def test_on_ac_it_starts(self):
        qcshorts.refuse_on_battery(argparse.Namespace(on_battery=False), self.root)

    def test_pulling_the_charger_mid_render_stops_between_frames_and_a_rerun_resumes(self):
        def pull():
            time.sleep(0.3)
            supply(self.root, "AC", type="Mains", online="0")
            supply(self.root, "BAT0", type="Battery", status="Discharging")
        import threading
        threading.Thread(target=pull, daemon=True).start()
        with mock.patch.object(qcpower, "POLL_S", 0.05):
            with self.assertRaises(SystemExit) as e:
                qcshorts.run_blender(self.tmp.name, self.plan, self.log, power_root=self.root)
        self.assertIn("charger was pulled", str(e.exception.code))
        done = sorted(os.listdir(self.frames))
        self.assertGreater(len(done), 0)
        self.assertLess(len(done), 200)                    # stopped early, frames kept
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.plan), "STOP_ON_BATTERY")))
        supply(self.root, "AC", type="Mains", online="1")
        supply(self.root, "BAT0", type="Battery", status="Charging")
        with mock.patch.object(qcpower, "POLL_S", 0.05):
            qcshorts.run_blender(self.tmp.name, self.plan, self.log, power_root=self.root)
        self.assertEqual(len(os.listdir(self.frames)), 200)
        with open(self.log) as f:
            self.assertNotIn("frame 1/200", f.read())    # the rerun skipped the kept frames

    def test_on_battery_flag_keeps_rendering_without_a_charger(self):
        supply(self.root, "AC", type="Mains", online="0")
        supply(self.root, "BAT0", type="Battery", status="Discharging")
        with mock.patch.object(qcpower, "POLL_S", 0.01):
            qcshorts.run_blender(self.tmp.name, self.plan, self.log, guard=False, power_root=self.root)
        self.assertEqual(len(os.listdir(self.frames)), 200)


if __name__ == "__main__":
    unittest.main()
