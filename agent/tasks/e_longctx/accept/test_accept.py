import unittest
import aioloop as a


def run(c):
    async def g():
        t = a.ensure_future(c); done, _ = await a.wait({t}, timeout=3)
        if not done: t.cancel(); raise AssertionError("hang")
        return t.result()
    return a.run(g())


class T(unittest.TestCase):
    def test_1_queue_lost_wakeup(self):
        async def m():
            q = a.Queue(); x = a.ensure_future(q.get()); y = a.ensure_future(q.get()); await a.sleep(0)
            q.put_nowait(1); x.cancel(); await a.sleep(0); await a.sleep(0); await a.sleep(0)
            assert y.done() and y.result() == 1, "lost wakeup"
        run(m())

    def test_2_split_separator(self):
        async def m():
            for sep in (b"\r\n", b"--end--"):
                for cut in range(1, len(sep)):
                    r = a.StreamReader(); t = a.ensure_future(r.readuntil(sep)); await a.sleep(0)
                    r.feed_data(b"hello" + sep[:cut]); await a.sleep(0); await a.sleep(0)
                    r.feed_data(sep[cut:] + b"rest"); await a.sleep(0); await a.sleep(0); await a.sleep(0)
                    assert t.done(), (sep, cut); assert t.result() == b"hello" + sep
        run(m())

    def test_3_semaphore_leak(self):
        async def m():
            s = a.Semaphore(1); await s.acquire()
            t = a.ensure_future(s.acquire()); await a.sleep(0); s.release(); t.cancel()
            try: await t
            except a.CancelledError: pass
            assert not s.locked(), "slot leaked"
            await s.acquire(); s.release()
        run(m())

    def test_4_timeout(self):
        async def m():
            try:
                async with a.timeout(0.01): await a.sleep(1)
            except TimeoutError: return 1
        self.assertEqual(run(m()), 1)

    def test_5_smoke(self):
        async def m():
            async with a.TaskGroup() as g: x = g.create_task(a.sleep(0, 1)); y = g.create_task(a.sleep(0, 2))
            t = a.current_task(); t.cancel()
            try:
                async with a.timeout(5): await a.sleep(1)
            except a.CancelledError: t.uncancel()
            return x.result() + y.result()
        self.assertEqual(run(m()), 3)


if __name__ == "__main__":
    unittest.main()
