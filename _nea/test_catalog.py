import json
import unittest
from datetime import date
from update import RULES, SITE, attribute, last_closed, rank, OTHER


class CatalogTests(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(last_closed(date(2027,1,1)), date(2026,12,31))
        self.assertEqual(last_closed(date(2024,3,1)), date(2024,2,29))

    def test_rules(self):
        rules = json.loads(RULES.read_text(encoding="utf8"))
        def origin(code, label, obj=""):
            return attribute(dict(id=obj, st=code, pr=label), rules)[0]
        self.assertEqual(origin("Y89","Proxima Centauri Observatory, Valdin"), "欧洲")
        self.assertEqual(origin("J04","ESA OGS"), "欧洲")
        self.assertEqual(origin("L51","MARGO, Nauchnyi"), "俄罗斯")
        self.assertEqual(origin("L51","Pan-STARRS 1"), "美国")
        self.assertEqual(origin("G96","PMO NEO Survey Program"), "中国")
        self.assertEqual(origin("K95","WISE","2015 UM67"), "俄罗斯")
        self.assertEqual(origin("J43","Morocco Oukaimeden Sky Survey"), "国际合作")
        self.assertEqual(origin("F51","New team"), "美国")
        self.assertEqual(origin("W76","CHILESCOPE Observatory, Rio Hurtado","2025 WF"), "智利")
        self.assertEqual(origin("W76","Pan-STARRS 1"), "美国")
        self.assertEqual(origin("W68","ATLAS Chile, Rio Hurtado"), "美国")
        self.assertEqual(origin("W68","Unknown survey"), "智利")
        self.assertEqual(origin("247","Roving Observer"), "待核实")
        self.assertEqual(origin("T14","Canada-France-Hawaii Telescope, Maunakea"), "美国")
        self.assertEqual(origin("???","Unlisted"), "待核实")

    def test_rollup(self):
        data = {"months":{"2025-12":{"欧洲":{"001":[2,0,0]}},
                          "2026-01":{"美国":{"002":[0,1,0]}},
                          "2026-02":{"美国":{"002":[0,0,8]}}}}
        self.assertEqual(rank(data,"2026-01"),[("欧洲",2),("美国",1)])
        self.assertEqual(rank(data,"2026-01",True),[("美国",1)])

    def test_site_data(self):
        data = json.loads((SITE / "data.json").read_text(encoding="utf8"))
        self.assertEqual(data["schema"],1)
        self.assertEqual(data["first"],"1898-08")
        self.assertEqual(max(data["months"]),data["cutoff"][:7])
        self.assertGreaterEqual(data["total"],42000)
        sums = [0]*3
        for key,regions in data["months"].items():
            date.fromisoformat(key+"-01")
            for region,stations in regions.items():
                self.assertNotIn(region, ("法国","英国","德国","西班牙","匈牙利","欧洲航天局","意大利"))
                for st, v in stations.items():
                    self.assertEqual(len(v),3)
                    self.assertIn(region+":"+st,data["stations"])
                    for i,n in enumerate(v):
                        self.assertTrue(isinstance(n,int) and n>=0)
                        sums[i]+=n
        self.assertEqual(sums,[data["families"][k] for k in ("Aten","Apollo","Amor")])
        self.assertEqual(sum(sums),data["total"])
        self.assertEqual(sum(x[2] for x in data["pending"]),
                         dict(rank(data, data["cutoff"][:7])).get(OTHER[-1],0))
