"""qckit -> QCCore plan file (#130): a Plan written as QCCore's PlanCodec, as JSON."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(TREE, "quarterchunk"), os.path.join(TREE, "builds"), TREE]

from qckit import Plan, qcplan                                     # noqa: E402
import qc_planetarium as planetarium                                # noqa: E402

STYLE = dict(planetarium.DOME)
ROAD = {"floor": {1: "minecraft:stone", 2: "minecraft:andesite", 3: "minecraft:andesite",
                  4: "minecraft:polished_andesite"},
        "joint": {1: "minecraft:sea_lantern"}, "over": None,
        "post": {1: ["minecraft:stone_brick_wall", "minecraft:lantern"]},
        "medallion": "minecraft:chiseled_stone_bricks", "centre": None}


def street(**kw):
    p = Plan("t", pieces=kw.pop("pieces", True))
    p.map("""
        #####
        #AAA#
        #AAA#
        #####
    """)
    p.road("#", blocks=ROAD)
    p.building("A", kw.pop("template", "house"), blocks=STYLE, storeys=kw.pop("storeys", 2), **kw)
    return p.build()


def cells(d, key):
    return {(e["x"], e["y"], e["z"]): e for e in d[key]}


class QcPlanTest(unittest.TestCase):
    def test_units_layers_roads_and_the_building(self):
        d = qcplan.to_qcplan(street())
        self.assertEqual(d["qcplan"], 1)
        self.assertEqual([l["y"] for l in d["units"]["layers"]], [1, 2])     # storey s = layer s+1
        self.assertEqual(len(d["unitBuildings"]), 12)
        self.assertEqual({e["b"] for e in d["unitBuildings"]}, {"a"})
        self.assertEqual(d["buildings"]["a"]["template"], "house")
        self.assertEqual(d["buildings"]["a"]["options"], {})
        roads = cells(d, "roads")
        self.assertIn((0, 1, 0), roads)
        self.assertNotIn((1, 1, 1), roads)
        self.assertEqual(d["unsupported"], [])
        self.assertEqual(d["source"]["buildings"], {"a": "A:house"})
        self.assertEqual([qcplan.key_name(i) for i in (0, 25, 26, 27)], ["a", "z", "za", "zb"])
        json.dumps(d)                                                     # all plain JSON

    def test_styles_are_flattened_to_qccore_roles(self):
        d = qcplan.to_qcplan(street())
        road = d["styles"][d["roads"][0]["s"]]
        self.assertEqual(road["kind"], "road")
        self.assertEqual(road["blocks"]["floor4"], "minecraft:polished_andesite")
        self.assertEqual(road["blocks"]["joint1"], "minecraft:sea_lantern")
        self.assertEqual(road["blocks"]["post1"], "minecraft:stone_brick_wall,minecraft:lantern")
        self.assertNotIn("over1", road["blocks"])                        # None: unset
        self.assertEqual(qcplan.style_blocks({"wall_mix": {"b:y": 0.2, "a:x": 0.1}})["wall_mix"],
                         "a:x=0.1,b:y=0.2")
        self.assertEqual(qcplan.style_blocks({"shutter": None, "wall_mix": {}}), {})

    def test_overrides_become_strings_and_pieces_off_pins_the_facade(self):
        o = qcplan.to_qcplan(street(roof="gable", roof_axis="x", sills=False,
                                    facade=["arched", "balcony"]))["buildings"]["a"]["options"]
        self.assertEqual(o, {"roof": "gable", "roof_axis": "x", "sills": "false",
                             "facade": "arched|balcony"})
        # a Plan with pieces=False: the template's own facade, so QCCore adds no pieces
        o = qcplan.to_qcplan(street(pieces=False))["buildings"]["a"]["options"]
        self.assertEqual(o, {"facade": "punched"})
        o = qcplan.to_qcplan(street(template="qc_raw", pieces=False))["buildings"]["a"]["options"]
        self.assertEqual(o, {})                                          # qc_raw has no pieces

    def test_party_doors_and_rooms(self):
        d = qcplan.to_qcplan(street(party={(1, 1, "E"): "open", (2, 1, 1, "S"): "wall"},
                                    doors=[(2, 1, "N")], storeys=3,
                                    floorless={(1, 1): (2, 3)}))
        units = {(u["x"], l["y"], u["z"]): u for l in d["units"]["layers"] for u in l["units"]}
        # open on every storey of (1,1)|(2,1): the gate flag alone, on both units
        for y in (1, 2, 3):
            self.assertEqual((units[(1, y, 1)]["w"], units[(1, y, 1)]["g"]), (0, 2))
            self.assertEqual((units[(2, y, 1)]["w"] & 8, units[(2, y, 1)]["g"]), (0, 8))
        # a wall at storey 1 (layer 2) only, between (2,1) and (2,2)
        self.assertEqual(units[(2, 2, 2)]["w"] & 1, 1)
        self.assertEqual(units[(2, 2, 1)]["w"] & 4, 4)
        self.assertEqual(units[(2, 1, 2)]["w"], 0)
        self.assertEqual(d["buildings"]["a"]["options"]["doors"], "one")
        self.assertEqual(d["doors"], [{"x": 2, "y": 1, "z": 1, "d": 1}])  # N = bit 0
        self.assertEqual(d["rooms"], [{"x": 1, "y": 3, "z": 1, "r": "floorless"}])

    def test_what_qccore_cannot_take_is_listed(self):
        d = qcplan.to_qcplan(street(finish=lambda b: None,
                                    facade_at={(1, 1, 0, "N"): "oculus"}))
        lost = d["unsupported"]
        self.assertTrue(any("finish=" in l for l in lost), lost)
        self.assertTrue(any("facade_at" in l for l in lost), lost)

    def test_save_writes_the_file(self):
        p = street()
        with tempfile.TemporaryDirectory() as tmp:
            path = qcplan.save(p, os.path.join(tmp, "t.qcplan.json"))
            with open(path) as f:
                self.assertEqual(json.load(f)["buildings"]["a"]["template"], "house")


if __name__ == "__main__":
    unittest.main()
