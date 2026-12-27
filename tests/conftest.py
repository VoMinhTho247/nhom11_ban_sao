"""Cau hinh chung cho pytest. Thu muc src da duoc pytest.ini (pythonpath = src) dua vao duong dan.
Moi tep kiem thu trong tests/ nhap goi bang cung mot cach:
    from khung_gio_tv.lam_sach import BoLamSach

Khong dung `from src.khung_gio_tv...`: hai ten nhap khac nhau se tao hai ban sao cua cung
mot mo-dun, khien pytest.raises khong bat duoc ngoai le (hai lop LoiDuLieu khac nhau).
"""
import pytest


@pytest.fixture
def cau_hinh_mac_dinh():
    """CauHinh doc tu cau_hinh.yaml mac dinh, dung chung cho cac kiem thu.

    Tham so:
        Khong co.

    Tra ve:
        Doi tuong CauHinh.

    Ngoai le:
        LoiCauHinh: khi cau_hinh.yaml khong hop le.
    """
    from khung_gio_tv.cau_hinh import CauHinh

    return CauHinh.mac_dinh()