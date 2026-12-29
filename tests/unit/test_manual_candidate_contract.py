from app.api.v1.manual_candidates import _empty_extraction
from app.models.manual_candidate import ManualCandidateImage


def test_extraction_contract_marks_unknown_fields_unavailable():
    data = _empty_extraction()
    assert data["brand"]["status"] == "unavailable"
    assert data["price"]["value"] is None


def test_image_hash_is_stable():
    assert ManualCandidateImage.hash_bytes(b"same") == ManualCandidateImage.hash_bytes(b"same")
    assert ManualCandidateImage.hash_bytes(b"same") != ManualCandidateImage.hash_bytes(b"other")
