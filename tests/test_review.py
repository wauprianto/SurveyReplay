"""Aggregate review views, bounded integrity imports, and synthetic results."""

import copy
import hashlib
import json
import unittest

from surveyreplay import ReplayError, audit
from surveyreplay.demo import demo, form
from surveyreplay.review import (
    MAX_BUNDLE_BYTES,
    build_timeline,
    create_review,
    export_bundle,
    import_bundle,
    make_snapshot,
    render_bundle_html,
    render_bundle_json,
)


def resign(item):
    """A digest is NOT a signature; deliberately rehash hostile data for tests."""
    body = {k: v for k, v in item.items() if k != "sha256"}
    payload = json.dumps(
        body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()
    item["sha256"] = hashlib.sha256(payload).hexdigest()
    return item


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = demo(weight="weight", group="area")

    def snapshot(self, before="v1", after="v2"):
        return make_snapshot(self.report, before, after)

    def record(self, snapshot, note="Synthetic methods reviewed."):
        return create_review(
            snapshot,
            reviewer="reviewer-1",
            role="researcher",
            decision="request_changes",
            comment=note,
            timestamp="2027-01-01T00:00:00Z",
        )

    def test_real_synthetic_aggregate_and_privacy(self):
        report = copy.deepcopy(self.report)
        report["forms"][0]["id"] = "PRIVATE_FORM_ID"
        report["options"]["target"] = "PRIVATE_FIELD"
        report["groups"][0]["label"] = "PRIVATE_PERSON"
        report["changes"][0]["before"] = "PRIVATE_FORM_TEXT"
        report["responses"] = ["PRIVATE_RAW_RESPONSE"]
        private_hash = report["sha256"]["data"]
        snap = make_snapshot(report, "v1", "v2")
        bundle = export_bundle([snap])
        self.assertEqual(snap["summary"]["status"], "available")
        self.assertAlmostEqual(snap["summary"]["before"]["estimate"], 46.42857142857143)
        self.assertEqual(snap["summary"]["after"]["estimate"], 50)
        self.assertAlmostEqual(snap["summary"]["delta"], 25 / 7)
        self.assertEqual(snap["summary"]["flow"]["left"], 200)
        for forbidden in (
            "PRIVATE_FORM_ID",
            "PRIVATE_FIELD",
            "PRIVATE_PERSON",
            "PRIVATE_FORM_TEXT",
            "PRIVATE_RAW_RESPONSE",
            private_hash,
            "weighted_sum",
        ):
            self.assertNotIn(forbidden.encode(), bundle)

    def test_small_cell_and_comparison_only(self):
        small = audit(
            json.dumps(form(15)).encode(),
            json.dumps(form(18)).encode(),
            b"age,working\n15,yes\n18,no\n19,yes\n",
            target="working",
            positive="yes",
        )
        self.assertEqual(
            make_snapshot(small, "v1", "v2")["summary"], {"status": "suppressed"}
        )
        diff = audit(json.dumps(form(15)).encode(), json.dumps(form(18)).encode())
        self.assertEqual(
            make_snapshot(diff, "v1", "v2")["summary"], {"status": "not_computed"}
        )

    def test_ordered_alias_chain(self):
        a, b = self.snapshot(), self.snapshot("v2", "v3")
        self.assertEqual(build_timeline([a, b]), [a, b])
        for broken in (
            [b, a],
            [a, self.snapshot("v3", "v4")],
            [a, self.snapshot("v2", "v1")],
            [],
        ):
            with self.subTest(broken=broken), self.assertRaises(ReplayError):
                build_timeline(broken)

    def test_roundtrip_and_determinism(self):
        snap = self.snapshot()
        note = self.record(snap)
        bundle = export_bundle([snap], [note])
        self.assertEqual(bundle, export_bundle([snap], [note]))
        imported = import_bundle(bundle)
        self.assertEqual(
            export_bundle(
                imported["timeline"], imported["reviews"], imported["sections"]
            ),
            bundle,
        )
        self.assertEqual(render_bundle_html(bundle), render_bundle_html(bundle))
        self.assertEqual(render_bundle_json(bundle), render_bundle_json(bundle))

    def test_report_sections_xss_escape(self):
        snap = self.snapshot()
        note = self.record(snap, "<script>alert(1)</script>")
        bundle = export_bundle([snap], [note], sections=("reviews", "timeline"))
        page = render_bundle_html(bundle)
        self.assertNotIn(b"<script>", page)
        self.assertIn(b"&lt;script&gt;", page)
        self.assertIn(b"default-src", page)
        view = json.loads(render_bundle_json(bundle))
        self.assertEqual(set(view["sections"]), {"timeline", "reviews"})
        self.assertEqual(view["section_order"], ["reviews", "timeline"])
        self.assertNotIn(b"estimate", render_bundle_json(bundle))
        # A view is not a portable integrity bundle.
        with self.assertRaises(ReplayError):
            import_bundle(render_bundle_json(bundle))

        without_reviews = export_bundle([snap], [note], sections=("summary",))
        self.assertNotIn(b"alert(1)", render_bundle_html(without_reviews))
        self.assertNotIn(b"alert(1)", render_bundle_json(without_reviews))

    def test_edit_fails_integrity_even_when_outer_bundle_rehashed(self):
        snap = self.snapshot()
        data = import_bundle(export_bundle([snap], [self.record(snap)]))
        data["reviews"][0]["comment"] = "Changed without consent."
        with self.assertRaises(ReplayError):
            import_bundle(json.dumps(resign(data)).encode())

        data = import_bundle(export_bundle([snap]))
        data["timeline"][0]["summary"]["before"]["estimate"] = 2
        with self.assertRaises(ReplayError):
            import_bundle(json.dumps(resign(data)).encode())

    def test_resigned_hostile_schema_rejected(self):
        snap = self.snapshot()
        data = import_bundle(export_bundle([snap]))
        data["timeline"][0]["raw_responses"] = ["secret"]
        resign(data["timeline"][0])
        with self.assertRaises(ReplayError):
            import_bundle(json.dumps(resign(data)).encode())

        data = import_bundle(export_bundle([snap]))
        # An internally inconsistent aggregate must not be accepted even
        # if someone can produce new hashes.
        data["timeline"][0]["summary"]["before"]["eligible"] = 1
        resign(data["timeline"][0])
        with self.assertRaises(ReplayError):
            import_bundle(json.dumps(resign(data)).encode())

    def test_unknown_reference_duplicate_review_and_section(self):
        snap = self.snapshot()
        record = self.record(snap)
        for snapshots, reviews, sections in [
            ([self.snapshot("v2", "v3")], [record], ("reviews",)),
            ([snap], [record, record], ("reviews",)),
            ([snap], [record], ("reviews", "reviews")),
            ([snap], [], ("raw_responses",)),
        ]:
            with self.assertRaises(ReplayError):
                export_bundle(snapshots, reviews, sections)

    def test_import_limits_and_strict_json(self):
        for payload in (
            b"",
            b" " * (MAX_BUNDLE_BYTES + 1),
            b'{"schema":1,"schema":1}',
            b'{"schema":NaN}',
            b"[" * 2_000 + b"]" * 2_000,
            b"\xff",
            b"null",
        ):
            with self.subTest(size=len(payload)), self.assertRaises(ReplayError):
                import_bundle(payload)

    def test_note_limits_and_explicit_timestamp(self):
        snap = self.snapshot()
        for note in (
            "example@example.com",
            "password: xyz",
            "ID 123456789",
            "\x00",
            "a" * 501,
            "bad\u202eorder",
        ):
            with self.assertRaises(ReplayError):
                self.record(snap, note)
        with self.assertRaises(ReplayError):
            create_review(
                snap,
                reviewer="reviewer-1",
                role="researcher",
                decision="approve",
                timestamp="2027-02-30T00:00:00Z",
            )
        with self.assertRaises(ReplayError):
            create_review(
                snap,
                reviewer="name@example.com",
                role="researcher",
                decision="approve",
                timestamp="2027-01-01T00:00:00Z",
            )

    def test_hashes_not_signatures(self):
        snap = self.snapshot()
        record = self.record(snap)
        bundle = import_bundle(export_bundle([snap], [record]))
        bundle["reviews"][0]["comment"] = "Unverified new note."
        resign(bundle["reviews"][0])
        forged = json.dumps(resign(bundle)).encode()
        # This is expected and documented: no key or identity authority exists.
        self.assertEqual(
            import_bundle(forged)["reviews"][0]["comment"], "Unverified new note."
        )
        self.assertIn(b"not a signature", render_bundle_html(forged))


if __name__ == "__main__":
    unittest.main()
