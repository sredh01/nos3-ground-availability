# Reads telemetry counters from the YAMCS REST API
import json
import time
import urllib.request

class Yamcs:
    def __init__(self, cfg):
        self.cfg = cfg

    def count(self, link):
        # Total packets YAMCS has received on 'link'
        
        url = f"{self.cfg.yamcs_url}/api/links/{self.cfg.instance}/{link}"
        with urllib.request.urlopen(url, timeout=5) as r:
            return int(json.load(r).get("dataInCount", 0))

    def rates(self, seconds):
        # (main, bypass) packets per second measured over a window of 'seconds'

        links = (self.cfg.main_link, self.cfg.bypass_link)
        before = [self.count(l) for l in links]
        time.sleep(seconds)
        after = [self.count(l) for l in links]
        return tuple(round((a - b) / seconds, 2) for a, b in zip(after, before))

    def wait_for_telemetry(self, timeout):
        # Seconds until the main link starts moving again, or None after a 'timeout'

        start, t0 = self.count(self.cfg.main_link), time.time()
        while time.time() - t0 < timeout:
            if self.count(self.cfg.main_link) != start:
                return round(time.time() - t0, 1)
            time.sleep(0.2)
        return None
