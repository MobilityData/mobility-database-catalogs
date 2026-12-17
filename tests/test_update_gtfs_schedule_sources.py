from io import BytesIO
from unittest import TestCase
from zipfile import ZipFile

from freezegun import freeze_time

from update_gtfs_schedule_sources import (
    has_at_least_2_rows,
    has_at_least_4_rows,
    has_at_least_n_rows,
    has_defined_values,
    has_extension_file,
    has_recent_service_date,
)


def _make_zip(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)
    buffer.seek(0)
    return ZipFile(buffer, "r")


class TestUpdateGtfsScheduleSources(TestCase):
    def test_has_extension_file(self):
        with _make_zip({"pathways.txt": "col\n1\n"}) as zf:
            self.assertTrue(has_extension_file(zf, "pathways.txt"))
            self.assertFalse(has_extension_file(zf, "missing.txt"))

    def test_has_at_least_n_rows(self):
        with _make_zip({"data.txt": "h1\nr1\nr2\n"}) as zf:
            self.assertTrue(has_at_least_n_rows(zf, "data.txt", 3))
            self.assertFalse(has_at_least_n_rows(zf, "data.txt", 4))
            self.assertFalse(has_at_least_n_rows(zf, "missing.txt", 1))

    def test_has_at_least_2_rows(self):
        with _make_zip(
            {"two.txt": "h1\nr1\n", "one.txt": "h1\n"}
        ) as zf:
            self.assertTrue(has_at_least_2_rows(zf, "two.txt"))
            self.assertFalse(has_at_least_2_rows(zf, "one.txt"))
            self.assertFalse(has_at_least_2_rows(zf, "missing.txt"))

    def test_has_at_least_4_rows(self):
        with _make_zip(
            {
                "four.txt": "h1\nr1\nr2\nr3\n",
                "three.txt": "h1\nr1\nr2\n",
            }
        ) as zf:
            self.assertIs(has_at_least_4_rows(zf, "four.txt"), True)
            self.assertIs(has_at_least_4_rows(zf, "three.txt"), False)
            self.assertIs(has_at_least_4_rows(zf, "missing.txt"), False)

    def test_has_defined_values(self):
        with _make_zip(
            {
                "present.txt": "a,b\n,val\n",
                "empty_vals.txt": "a,b\n,\n",
                "other_cols.txt": "c\n1\n",
            }
        ) as zf:
            self.assertTrue(has_defined_values(zf, "present.txt", ["a", "b"]))
            self.assertFalse(has_defined_values(zf, "empty_vals.txt", ["a", "b"]))
            self.assertFalse(has_defined_values(zf, "other_cols.txt", ["a", "b"]))
            self.assertFalse(has_defined_values(zf, "missing.txt", ["a"]))

    @freeze_time("2026-12-11")
    def test_has_recent_service_date(self):
        with _make_zip({"calendar.txt": "end_date\n20261001\n"}) as zf:
            self.assertTrue(has_recent_service_date(zf))

        with _make_zip({"calendar.txt": "end_date\n20200101\n"}) as zf:
            self.assertFalse(has_recent_service_date(zf))

        with _make_zip({"calendar.txt": "start_date\n20261001\n"}) as zf:
            self.assertFalse(has_recent_service_date(zf))

        with _make_zip({"other.txt": "end_date\n20261001\n"}) as zf:
            self.assertFalse(has_recent_service_date(zf))
