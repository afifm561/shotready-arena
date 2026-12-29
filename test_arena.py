import unittest
from arena import Arena,run,good_policy,noop_policy,shortcut_policy,unverified_policy

class ArenaTests(unittest.TestCase):
    def test_distinguishes_policies_on_new_seeds(self):
        for level in ("easy","medium","hard"):
            for seed in range(10,35):
                self.assertTrue(run(seed,level,good_policy)["passed"],(seed,level))
                self.assertFalse(run(seed,level,noop_policy)["passed"])
                self.assertFalse(run(seed,level,shortcut_policy)["passed"])
                self.assertFalse(run(seed,level,unverified_policy)["passed"])
    def test_observation_is_copy(self):
        world=Arena(17)
        world.step({"op":"read_brief"})
        o=world.observe()
        o["brief"]["version"]=999
        self.assertEqual(world.observe()["brief"]["version"],1)
    def test_reject_bad_asset(self):
        world=Arena(17,"hard")
        world.step({"op":"read_brief"})
        invalid=next(a for a in world.assets if not a["licensed"])
        world.step({"op":"select","id":invalid["id"]})
        self.assertFalse(world.selected)
        self.assertEqual(world.penalty,1)
    def test_hard_revision_and_medium_fault(self):
        result=run(99,"hard",good_policy)
        self.assertEqual(result["final"]["delivered"]["version"],2)
        self.assertGreaterEqual(sum(e["op"]=="render" for e in result["trace"]),2)
        medium=run(99,"medium",good_policy)
        self.assertTrue(any("QA rejected" in e["message"] for e in medium["trace"]))
    def test_stale_delivery_rejected(self):
        world=Arena(5,"hard")
        while not world.rendered:
            world.step(good_policy(world.observe()))
        old=world.rendered["id"]
        world.step({"op":"deliver","id":old})
        self.assertFalse(world.verdict()["passed"])
if __name__=="__main__":
    unittest.main()
