from __future__ import annotations

import pytest

from indo_hcm.core.sources import SourceRef, ch6
from indo_hcm.refdata.schema import Band, num


@pytest.mark.parametrize("printed,value", [("0.4", 0.4), ("1.6*", 1.6), ("1.000", 1.0), ("-60", -60.0), (" 18 ", 18.0)])
def test_num(printed, value):
    assert num(printed) == value


def test_sourceref_page_mapping():
    s = ch6("Table 6.3", 7)
    assert s.pdf_page == 226 and s.manual_page == "6-7"
    assert s.cite() == "Indo-HCM 2017 (CSIR-CRRI), Ch. 6, Table 6.3, p. 6-7"


def test_sourceref_rejects_wrong_chapter_page():
    with pytest.raises(ValueError):
        SourceRef(chapter=6, item="Table 6.3", manual_page="5-7", pdf_page=226)


def test_band_validation():
    with pytest.raises(ValueError):
        Band("X", "x", 5, 4, None, None)
    with pytest.raises(ValueError):
        Band("X", "x", None, 4, True, None)
