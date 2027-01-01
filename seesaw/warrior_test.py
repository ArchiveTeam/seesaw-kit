import io
import unittest

from seesaw import warrior


HEADER = u"""Inter-|   Receive                                                |  Transmit
 face |bytes packets errs drop fifo frame compressed multicast|bytes packets errs drop fifo colls carrier compressed
"""
LO = u"    lo: 10 1 0 0 0 0 0 0 10 1 0 0 0 0 0 0\n"
ENP = u"enp2s0: 123 2 0 0 0 0 0 0 456 3 0 0 0 0 0 0\n"
ETH = u"  eth0: 50 1 0 0 0 0 0 0 60 1 0 0 0 0 0 0\n"
BRIDGE = u" br-01: 70 1 0 0 0 0 0 0 80 1 0 0 0 0 0 0\n"


class BandwidthMonitorTest(unittest.TestCase):
    def setUp(self):
        warrior.open = self.open_dev
        self.addCleanup(delattr, warrior, 'open')

    def open_dev(self, path):
        self.assertEqual(path, '/proc/net/dev')
        return io.StringIO(HEADER + self.rows)

    def test_single_non_loopback(self):
        self.rows = LO + ENP
        monitor = warrior.BandwidthMonitor('eth0')
        self.assertEqual(monitor.prev_stats, [123, 456])
        self.rows = LO + ENP.replace('123', '223')
        monitor.prev_time -= 1
        monitor.update()
        self.assertEqual(monitor.current_stats()['received'], 223)

    def test_eth0_preferred(self):
        self.rows = LO + ENP + BRIDGE + ETH
        self.assertEqual(warrior.BandwidthMonitor('eth0').prev_stats, [50, 60])

    def test_no_clear_choice(self):
        for self.rows in (LO + ENP + BRIDGE, LO, u''):
            self.assertIsNone(warrior.BandwidthMonitor('eth0').prev_stats)

    def test_interface_change_starts_new_sample(self):
        self.rows = LO + ENP
        monitor = warrior.BandwidthMonitor('eth0')
        self.rows += ETH
        monitor.update()
        self.assertEqual(monitor.prev_stats, [50, 60])
        self.assertIsNone(monitor.current_stats())
