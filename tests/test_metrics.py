import copy,sys,unittest
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from build import render,read_data,validate
from citations import doi_key,refresh

class MetricTests(unittest.TestCase):
    def test_refresh_and_failure_preserves_dated_values(self):
        doi="10.1234/example"; items=[{"doi_link":"https://doi.org/"+doi}]
        cached={doi:{"count":4,"source":"Semantic Scholar","updatedAt":"2026-11-01"}}
        now=datetime(2026,12,19,tzinfo=timezone.utc)
        def failure(ids):raise OSError("offline")
        self.assertEqual(refresh(items,cached,failure,now),cached)
        def success(ids):
            self.assertEqual(ids,[doi])
            return [{"externalIds":{"DOI":doi.upper()},"citationCount":8}]
        updated=refresh(items,cached,success,now)
        self.assertEqual(updated[doi]["count"],8)
        self.assertEqual(updated[doi]["updatedAt"],"2026-12-19")
        def no_call(ids):self.fail("Fresh metric must not re-fetch")
        self.assertEqual(refresh(items,updated,no_call,now),updated)
        self.assertEqual(refresh(items,cached,lambda _: [{"externalIds":{"DOI":"10.9999/wrong"},"citationCount":88}],now),cached)
    def test_citation_badges_and_analytics_config(self):
        d=copy.deepcopy(read_data())
        d["site"]["goatcounterCode"]=""
        d["site"]["publicVisitCounter"]="off"
        self.assertNotIn('assets/analytics.js',render(d,"en","index",ROOT/"media"))
        article=d["publications"]["articles"][0]; doi=doi_key(article["doi_link"])
        d["_citation_metrics"]={doi:{"count":23,"updatedAt":"2026-12-19","source":"Semantic Scholar"}}
        for lang in ("en","tr"):
            page=render(d,lang,"publications",ROOT/"media")
            self.assertIn("citation-badge",page)
            self.assertIn("23",page);self.assertIn("Semantic Scholar · 2026-12-19",page)
        d["site"]["goatcounterCode"]="test-portfolio"
        page=render(d,"en","index",ROOT/"media")
        self.assertIn('data-analytics-code="test-portfolio"',page)
        self.assertNotIn('id="visit-counter"',page)
        d["site"]["publicVisitCounter"]="on"
        page=render(d,"tr","index",ROOT/"media")
        self.assertIn('id="visit-counter"',page)
        self.assertIn('../assets/analytics.js',page)
        d["site"]["goatcounterCode"]="abc.example.com"
        with self.assertRaises(ValueError):validate(d)
