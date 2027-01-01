import unittest
from collections import Counter

import httpx

from surveyreplay.demo import demo, form, sample, xlsx
from surveyreplay.review import import_bundle
from surveyreplay.studio import app
from surveyreplay.studio_demo import synthetic_replay


class SyntheticReplayTests(unittest.TestCase):
    def test_trace_matches_engine(self):
        for age in (15, 18, 21, 24):
            with self.subTest(age=age):
                result = demo(age=age)["result"]
                rows = synthetic_replay(age)["rows"]
                flows = Counter(row["flow"] for row in rows)
                self.assertEqual(
                    dict(flows),
                    {key: value for key, value in result["flow"].items() if value},
                )
                self.assertEqual(len(rows), result["n"])
                self.assertEqual(len({row["id"] for row in rows}), result["n"])
                for side in ("before", "after"):
                    self.assertEqual(
                        sum(row[f"{side}_visible"] is True for row in rows),
                        result[side]["eligible"],
                    )

    def test_historical_visibility_explains_skipped_question(self):
        row = synthetic_replay(18)["rows"][0]
        self.assertEqual(row["id"], "R-0001")
        self.assertTrue(row["before_visible"])
        self.assertFalse(row["after_visible"])
        self.assertEqual(row["before_value"], "yes")
        self.assertIsNone(row["after_value"])
        self.assertEqual(row["flow"], "left")


class StudioPrivacyTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_synthetic_mode_provides_trace(self):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1",
            headers={"X-Replay": "studio"},
        ) as client:
            page = await client.get("/?lang=id")
            self.assertEqual(page.status_code, 200)
            self.assertIn("replay-data", page.text)
            self.assertIn("R-0001", page.text)
            self.assertIn("no-store", page.headers["cache-control"])
            self.assertIn("'self'", page.headers["content-security-policy"])
            self.assertEqual((await client.get("/studio.css")).status_code, 200)
            uploaded = sample().splitlines()
            uploaded[0] += b",respondent_id"
            data = b"\n".join(
                [uploaded[0]] + [row + b",SECRET_ROW_ID" for row in uploaded[1:]]
            )
            files = {
                "before": ("a.xlsx", xlsx(form(15))),
                "after": ("b.xlsx", xlsx(form(18))),
                "data": ("private.csv", data),
            }
            for fmt in ("fragment", "json"):
                response = await client.post(
                    "/run",
                    files=files,
                    data={"target": "working", "positive": "yes", "fmt": fmt},
                )
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("SECRET_ROW_ID", response.text)
                self.assertNotIn("R-0001", response.text)
                self.assertNotIn("replay-data", response.text)

            review = await client.post(
                "/run",
                files=files,
                data={"target": "working", "positive": "yes", "fmt": "review-bundle"},
            )
            self.assertEqual(review.status_code, 200)
            self.assertIn(
                "surveyreplay.review.json", review.headers["content-disposition"]
            )
            self.assertNotIn("SECRET_ROW_ID", review.text)
            bundle = import_bundle(review.content)
            self.assertEqual(len(bundle["timeline"]), 1)
            self.assertEqual(bundle["timeline"][0]["before_label"], "Original")
            self.assertEqual(bundle["timeline"][0]["after_label"], "Revised")
            self.assertFalse(bundle["reviews"])
