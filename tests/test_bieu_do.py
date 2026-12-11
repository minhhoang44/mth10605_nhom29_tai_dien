from phu_tai_dien import ve_bieu_do


def test_ve_png(sach, tmp_path):
    tep = ve_bieu_do(sach, tmp_path)
    assert len(tep) == 4
    for p in tep:
        assert p.parent == tmp_path and p.read_bytes().startswith(b"\x89PNG")
