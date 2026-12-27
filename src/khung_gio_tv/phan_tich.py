"""Phan tich khung ngay-gio phat song: tinh muc vuot troi cua diem so."""

import json
import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, ThieuCotError

NHAT_KY = logging.getLogger("chay.phan_tich")

THU_TRONG_TUAN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
CHI_SO = ("diem_imdb", "log_so_phieu")
COT_CAN_CHO_LOC = ("quoc_gia_mang", "loai_show", "ngay_cong_chieu", "diem_imdb", "so_phieu",
                   "gio_phat", "cac_ngay_phat", "loai_mang", "ma_tvmaze")
THE_LOAI_KHONG_RO = "Unknown"
COT_BANG_KHUNG = ["thu", "nhom_gio", "chi_so", "so_series", "du_mau", "trung_vi_khung",
                  "moc_chung", "vuot_troi_tho", "vuot_troi_dieu_chinh", "ty_le_con_lai_pct"]


class ChiSoVuotTroi:
    """Tinh muc vuot troi tho, vuot troi dieu chinh va ty le con lai."""

    def __init__(self, nguong_nhom_nho: int) -> None:
        """Khoi tao bo tinh chi so.

        Tham so:
            nguong_nhom_nho: nhom it series hon nguong thi lui ve loai mang, roi moc chung.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self.nguong_nhom_nho = nguong_nhom_nho

    def tinh_phan_du(self, series: pd.DataFrame, cot_gia_tri: str) -> pd.Series:
        """Phan du cua tung series so voi trung vi nhom (the loai x loai mang), co trong so.

        Tham so:
            series: moi dong mot series (ma_tvmaze duy nhat), co cot the loai va loai_mang.
            cot_gia_tri: cot can tinh.

        Tra ve:
            Series phan du, chi muc theo ma_tvmaze.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
        """
        _kiem_tra_cot(series, ["ma_tvmaze", "loai_mang", cot_gia_tri])
        gia_tri = series.set_index("ma_tvmaze")[cot_gia_tri]
        loai_mang = series.set_index("ma_tvmaze")["loai_mang"]
        moc_chung = self.trung_vi(gia_tri)
        trung_vi_mang = gia_tri.groupby(loai_mang).median()
        theo_the_loai = _tach_the_loai(series)
        theo_the_loai["gia_tri"] = theo_the_loai["ma_tvmaze"].map(gia_tri)
        theo_the_loai["loai_mang"] = theo_the_loai["ma_tvmaze"].map(loai_mang)
        chuan = {}
        for khoa, nhom in theo_the_loai.groupby(["the_loai", "loai_mang"]):
            if nhom["ma_tvmaze"].nunique() >= self.nguong_nhom_nho:
                chuan[khoa] = self.trung_vi_co_trong_so(nhom["gia_tri"], nhom["trong_so"])
            else:
                chuan[khoa] = trung_vi_mang.get(khoa[1], moc_chung)
        theo_the_loai["chuan"] = [chuan[(t, m)] for t, m in
                                  zip(theo_the_loai["the_loai"], theo_the_loai["loai_mang"])]
        theo_the_loai["chuan_nhan_trong_so"] = theo_the_loai["chuan"] * theo_the_loai["trong_so"]
        chuan_series = theo_the_loai.groupby("ma_tvmaze")["chuan_nhan_trong_so"].sum()
        return gia_tri - chuan_series.reindex(gia_tri.index)

    def bang_nhom_the_loai(self, series: pd.DataFrame) -> pd.DataFrame:
        """Liet ke cac nhom (the loai x loai mang) va cach tinh trung vi chuan cua tung nhom.

        Dung de bao cao bao nhieu series bi lui ve trung vi loai mang vi nhom qua nho.

        Tham so:
            series: moi dong mot series (ma_tvmaze duy nhat), co cot the loai va loai_mang.

        Tra ve:
            DataFrame cot the_loai, loai_mang, so_series, tong_trong_so, dung_trung_vi_nhom
            (True khi nhom co tu nguong_nhom_nho series; False thi lui ve trung vi loai mang),
            xep theo so_series giam dan.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
        """
        _kiem_tra_cot(series, ["ma_tvmaze", "loai_mang"])
        theo_the_loai = _tach_the_loai(series)
        theo_the_loai["loai_mang"] = theo_the_loai["ma_tvmaze"].map(
            series.set_index("ma_tvmaze")["loai_mang"])
        bang = (theo_the_loai.groupby(["the_loai", "loai_mang"])
                .agg(so_series=("ma_tvmaze", "nunique"), tong_trong_so=("trong_so", "sum"))
                .reset_index())
        bang["dung_trung_vi_nhom"] = bang["so_series"] >= self.nguong_nhom_nho
        return bang.sort_values(["so_series", "the_loai", "loai_mang"],
                                ascending=[False, True, True]).reset_index(drop=True)

    @staticmethod
    def trung_vi(mang: pd.Series) -> float:
        """Tinh trung vi bang NumPy, bo qua gia tri thieu.

        Tham so:
            mang: Series chua cac gia tri so.

        Tra ve:
            Trung vi (float), hoac NaN neu khong con gia tri nao.

        Ngoai le:
            Khong co.
        """
        sach = mang.dropna().to_numpy()
        return float(np.median(sach)) if len(sach) > 0 else float("nan")

    @staticmethod
    def trung_vi_co_trong_so(gia_tri: list[float] | np.ndarray | pd.Series,
                             trong_so: list[float] | np.ndarray | pd.Series) -> float:
        """Tinh trung vi co trong so.

        Tham so:
            gia_tri: day gia tri so.
            trong_so: day trong so duong, cung do dai.

        Tra ve:
            Trung vi co trong so; neu tong trong so dung bang mot nua tai mot gia tri thi lay
            trung binh gia tri do voi gia tri ke tiep. NaN neu khong co gia tri.

        Ngoai le:
            LoiDuLieu: khi hai day khac do dai.
        """
        gia_tri = np.asarray(gia_tri, dtype=float)
        trong_so = np.asarray(trong_so, dtype=float)
        if len(gia_tri) != len(trong_so):
            raise LoiDuLieu("gia_tri va trong_so phai cung do dai")
        giu = ~np.isnan(gia_tri) & (trong_so > 0)
        if not giu.any():
            return float("nan")
        gia_tri, trong_so = gia_tri[giu], trong_so[giu]
        thu_tu = np.argsort(gia_tri, kind="stable")
        gia_tri, tich_luy = gia_tri[thu_tu], np.cumsum(trong_so[thu_tu])
        nua = tich_luy[-1] / 2
        vi_tri = int(np.argmax(tich_luy >= nua - 1e-12))
        if np.isclose(tich_luy[vi_tri], nua) and vi_tri + 1 < len(gia_tri):
            return float((gia_tri[vi_tri] + gia_tri[vi_tri + 1]) / 2)
        return float(gia_tri[vi_tri])

    @staticmethod
    def doi_log_sang_phan_tram(chenh_log: float) -> float:
        """Doi chenh lech tren thang log thanh phan tram chenh lech tren thang goc.

        Tham so:
            chenh_log: hieu hai log tu nhien, vi du vuot troi tho cua log_so_phieu.

        Tra ve:
            (e^chenh_log - 1) * 100, lam tron 2 chu so; NaN neu dau vao la NaN.

        Ngoai le:
            Khong co.
        """
        if chenh_log is None or np.isnan(chenh_log):
            return float("nan")
        return round(float(np.expm1(chenh_log) * 100), 2)

    def bang_khung(self, series: pd.DataFrame, khung: pd.DataFrame,
                   tham_so: dict) -> pd.DataFrame:
        """Tinh bang vuot troi tho, vuot troi dieu chinh va ty le con lai cho tung khung.

        Vuot troi tho = trung vi cua khung - trung vi cua moi series.
        Vuot troi dieu chinh = trung vi phan du trong khung - trung vi phan du cua moi series,
        voi phan du la gia tri tru di trung vi nhom (the loai x loai mang). Tru di trung vi
        phan du chung de hai muc vuot troi cung mot moc so sanh.

        Tham so:
            series: moi dong mot series, co cot chi so va ma_tvmaze.
            khung: moi dong la mot (series, thu, nhom_gio).
            tham_so: tu CauHinh.cau_hinh_phan_tich (so_show_toi_thieu, nguong_vuot_troi_tho;
                nguong_vuot_troi_tho la mot so, hoac tu dien {ten chi so: nguong}).

        Tra ve:
            Bang moi dong la mot (khung, chi so), gom ca khung it mau (du_mau = False).
            ty_le_con_lai_pct chi co khi khung du mau va vuot troi tho dat nguong, vi chia cho
            mot so gan 0 cho ty le vo nghia (vi du 158% hay -61%),
            da lam tron 4 chu so.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
        """
        _kiem_tra_cot(khung, ["ma_tvmaze", "thu", "nhom_gio", *CHI_SO])
        dong = []
        for chi_so in CHI_SO:
            moc_chung = ChiSoVuotTroi.trung_vi(series[chi_so])
            phan_du = self.tinh_phan_du(series, chi_so)
            moc_phan_du = ChiSoVuotTroi.trung_vi(phan_du)
            khung_chi_so = khung.assign(phan_du=khung["ma_tvmaze"].map(phan_du))
            for (thu, gio), nhom in khung_chi_so.groupby(["thu", "nhom_gio"]):
                so_series = int(nhom["ma_tvmaze"].nunique())
                du_mau = so_series >= tham_so["so_show_toi_thieu"]
                trung_vi_khung = ChiSoVuotTroi.trung_vi(nhom[chi_so])
                tho = trung_vi_khung - moc_chung
                dieu_chinh = ChiSoVuotTroi.trung_vi(nhom["phan_du"]) - moc_phan_du
                du_lon = du_mau and tho >= _nguong_ty_le(tham_so, chi_so)
                ty_le = dieu_chinh / tho * 100 if du_lon else np.nan
                dong.append({"thu": thu, "nhom_gio": int(gio), "chi_so": chi_so,
                             "so_series": so_series, "du_mau": bool(du_mau),
                             "trung_vi_khung": trung_vi_khung, "moc_chung": moc_chung,
                             "vuot_troi_tho": tho, "vuot_troi_dieu_chinh": dieu_chinh,
                             "ty_le_con_lai_pct": ty_le})
        return _sap_xep_khung(pd.DataFrame(dong, columns=COT_BANG_KHUNG), ["chi_so"])

    def bang_khung_theo_loai_mang(self, series: pd.DataFrame, khung: pd.DataFrame,
                                  tham_so: dict) -> pd.DataFrame:
        """Tinh vuot troi tho cua tung khung, rieng trong tung loai mang.

        Moi loai mang co moc rieng (trung vi cua cac series cung loai mang). Neu mot khung van
        vuot troi khi chi so voi mang cung loai thi loi the khong den tu viec khung do tap trung
        mang quang ba hay mang cap.

        Tham so:
            series: moi dong mot series, co cot chi so, ma_tvmaze va loai_mang.
            khung: moi dong la mot (series, thu, nhom_gio), co cot loai_mang.
            tham_so: tu CauHinh.cau_hinh_phan_tich (so_show_toi_thieu).

        Tra ve:
            Bang moi dong la mot (loai mang, khung, chi so), da lam tron 4 chu so.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
        """
        _kiem_tra_cot(khung, ["ma_tvmaze", "thu", "nhom_gio", "loai_mang", *CHI_SO])
        dong = []
        for chi_so in CHI_SO:
            for loai_mang, nhom_mang in khung.groupby("loai_mang"):
                moc = ChiSoVuotTroi.trung_vi(series.loc[series["loai_mang"] == loai_mang, chi_so])
                for (thu, gio), nhom in nhom_mang.groupby(["thu", "nhom_gio"]):
                    so_series = int(nhom["ma_tvmaze"].nunique())
                    dong.append({"loai_mang": loai_mang, "thu": thu, "nhom_gio": int(gio),
                                 "chi_so": chi_so, "so_series": so_series,
                                 "du_mau": bool(so_series >= tham_so["so_show_toi_thieu"]),
                                 "moc_loai_mang": moc,
                                 "vuot_troi_trong_loai_mang":
                                     ChiSoVuotTroi.trung_vi(nhom[chi_so]) - moc})
        cot = ["loai_mang", "thu", "nhom_gio", "chi_so", "so_series", "du_mau",
               "moc_loai_mang", "vuot_troi_trong_loai_mang"]
        return _sap_xep_khung(pd.DataFrame(dong, columns=cot), ["chi_so", "loai_mang"])


# ---------------------------------------------------------------- ham tien ich

def _kiem_tra_cot(df: pd.DataFrame, cac_cot: list[str] | tuple[str, ...]) -> None:
    """Bao ThieuCotError neu bang thieu cot nao trong cac_cot."""
    thieu = [cot for cot in cac_cot if cot not in df.columns]
    if thieu:
        raise ThieuCotError(f"Bang thieu cot bat buoc: {', '.join(thieu)}")


def _nguong_ty_le(tham_so: dict, chi_so: str) -> float:
    """Nguong vuot troi tho de bao ty le con lai; nhan mot so hoac tu dien theo chi so."""
    nguong = tham_so["nguong_vuot_troi_tho"]
    if isinstance(nguong, dict):
        if chi_so not in nguong:
            raise LoiDuLieu(f"nguong_vuot_troi_tho thieu nguong cho chi so {chi_so}")
        return float(nguong[chi_so])
    return float(nguong)


def _sap_xep_khung(bang: pd.DataFrame, cot_dau: list[str]) -> pd.DataFrame:
    """Sap xep theo cot_dau, roi thu trong tuan (Monday truoc), roi nhom gio; lam tron 4 so."""
    bang = bang.assign(_thu=bang["thu"].map(THU_TRONG_TUAN.index))
    bang = bang.sort_values([*cot_dau, "_thu", "nhom_gio"]).drop(columns="_thu")
    return bang.round(4).reset_index(drop=True)


def _thanh_danh_sach(gia_tri: object) -> list[str]:
    """Doi gia tri o (list, mang, chuoi json hoac chuoi 'a,b') thanh danh sach chuoi.

    Chuoi dang "['Drama', 'Crime']" (khi pandas ghi list ra CSV) cung duoc tach dung.
    """
    if isinstance(gia_tri, str):
        try:
            gia_tri = json.loads(gia_tri)
        except ValueError:
            gia_tri = gia_tri.strip("[]").split(",")
        if isinstance(gia_tri, str):
            gia_tri = [gia_tri]
    if isinstance(gia_tri, (list, tuple, np.ndarray)):
        sach = [str(x).strip().strip("'\"").strip() for x in gia_tri]
        return [x for x in sach if x not in ("", "\\N", "nan", "None")]
    return []


class BoLocPhamVi:
    """Loc cac series thuoc pham vi phan tich theo cau_hinh.yaml."""

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Doc tham so loc tu cau hinh.

        Tham so:
            cau_hinh: CauHinh; neu None thi doc cau_hinh.yaml mac dinh.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self.tham_so = (cau_hinh or CauHinh.mac_dinh()).cau_hinh_phan_tich

    def loc(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
        """Loc bang theo tung dieu kien pham vi.

        Tham so:
            df: bang da lam sach.

        Tra ve:
            (bang da loc, tu dien so dong con lai sau tung buoc loc).

        Ngoai le:
            ThieuCotError: khi bang thieu cot can cho viec loc.
        """
        tham_so = self.tham_so
        _kiem_tra_cot(df, COT_CAN_CHO_LOC)
        nam = pd.to_datetime(df["ngay_cong_chieu"], errors="coerce").dt.year
        so_phieu = pd.to_numeric(df["so_phieu"], errors="coerce")
        gio = pd.to_datetime(df["gio_phat"].astype("string"), format="%H:%M", errors="coerce")
        co_lich = gio.notna() & df["cac_ngay_phat"].map(lambda x: len(_thanh_danh_sach(x)) > 0)
        cac_buoc = [
            ("mang_dung_quoc_gia", df["quoc_gia_mang"].eq(tham_so["quoc_gia_mang"])),
            ("dung_loai_show", df["loai_show"].eq(tham_so["loai_show"])),
            ("trong_pham_vi_nam", nam.between(*tham_so["pham_vi_nam"])),
            ("co_diem_imdb", pd.to_numeric(df["diem_imdb"], errors="coerce").notna()),
            ("du_so_phieu", so_phieu >= tham_so["nguong_so_phieu"]),
            ("co_lich_phat", co_lich),
            ("co_loai_mang", df["loai_mang"].notna()),
        ]
        mat_na = pd.Series(True, index=df.index)
        nhat_ky = {"ban_dau": int(len(df))}
        for ten, dieu_kien in cac_buoc:
            truoc = int(mat_na.sum())
            mat_na &= dieu_kien.fillna(False).astype(bool)
            nhat_ky[ten] = int(mat_na.sum())
            NHAT_KY.info("loc %s: vao=%d ra=%d bi_loai=%d", ten, truoc, nhat_ky[ten],
                         truoc - nhat_ky[ten])
        ket_qua = df[mat_na].copy()
        ket_qua["diem_imdb"] = pd.to_numeric(ket_qua["diem_imdb"], errors="coerce")
        ket_qua["so_phieu"] = so_phieu[mat_na]
        return ket_qua, nhat_ky


def loc_pham_vi(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> tuple[pd.DataFrame, dict]:
    """Loc cac series thuoc pham vi phan tich theo cau_hinh.yaml.

    Tham so:
        df: bang da lam sach.
        cau_hinh: CauHinh; neu None thi doc cau_hinh.yaml mac dinh.

    Tra ve:
        (bang da loc, tu dien so dong con lai sau tung buoc loc).

    Ngoai le:
        ThieuCotError: khi bang thieu cot can cho viec loc.
    """
    return BoLocPhamVi(cau_hinh).loc(df)


def _tach_the_loai(df: pd.DataFrame) -> pd.DataFrame:
    """Moi (series, the loai) mot dong, trong so 1/k. TVmaze uu tien, IMDb du phong."""
    dong = []
    for ma, tvmaze, imdb in zip(df["ma_tvmaze"], df["the_loai_tvmaze"], df["the_loai_imdb"]):
        cac = _thanh_danh_sach(tvmaze) or _thanh_danh_sach(imdb) or [THE_LOAI_KHONG_RO]
        cac = sorted(set(cac))
        dong.extend((ma, the_loai, 1.0 / len(cac)) for the_loai in cac)
    return pd.DataFrame(dong, columns=["ma_tvmaze", "the_loai", "trong_so"])


def _them_chi_so(df: pd.DataFrame) -> pd.DataFrame:
    """Them cot log_so_phieu (log tu nhien cua so phieu)."""
    ket_qua = df.copy()
    ket_qua["log_so_phieu"] = np.log(ket_qua["so_phieu"].astype(float))
    return ket_qua


def _them_khung_gio(df: pd.DataFrame, do_rong: int) -> pd.DataFrame:
    """Moi (series, thu, nhom_gio) mot dong; mot series chi tinh mot lan o moi khung."""
    gio = pd.to_datetime(df["gio_phat"].astype("string"), format="%H:%M", errors="coerce").dt.hour
    khung = df.assign(nhom_gio=(gio // do_rong) * do_rong,
                      thu=df["cac_ngay_phat"].map(_thanh_danh_sach))
    khung = khung.explode("thu").dropna(subset=["thu", "nhom_gio"])
    khung["nhom_gio"] = khung["nhom_gio"].astype(int)
    return khung.drop_duplicates(["ma_tvmaze", "thu", "nhom_gio"]).reset_index(drop=True)


def _chuan_bi(
    df: pd.DataFrame, cau_hinh: CauHinh | None,
) -> tuple[pd.DataFrame, pd.DataFrame, dict, dict]:
    """Loc, them chi so va khung gio. Tra ve (series, khung, tham_so, nhat_ky_loc)."""
    cau_hinh = cau_hinh or CauHinh.mac_dinh()
    tham_so = cau_hinh.cau_hinh_phan_tich
    da_loc, nhat_ky = loc_pham_vi(df, cau_hinh)
    da_loc = _them_chi_so(da_loc.drop_duplicates("ma_tvmaze"))
    for cot in ("the_loai_tvmaze", "the_loai_imdb"):
        if cot not in da_loc.columns:
            da_loc[cot] = None
    khung = _them_khung_gio(da_loc, tham_so["do_rong_nhom_gio"])
    return da_loc, khung, tham_so, nhat_ky


class BoTongHop:
    """Thong ke mo ta diem va so phieu theo cac cot nhom."""

    def __init__(self, theo: list[str]) -> None:
        """Khoi tao bo tong hop.

        Tham so:
            theo: danh sach ten cot dung de nhom.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi theo khong phai danh sach hoac rong.
        """
        if not isinstance(theo, list) or not theo:
            raise LoiDuLieu("theo phai la danh sach ten cot, khong duoc rong")
        self._theo = list(theo)

    @property
    def theo(self) -> list[str]:
        """Danh sach cot nhom.

        Tham so:
            Khong co.

        Tra ve:
            Ban sao danh sach ten cot.

        Ngoai le:
            Khong co.
        """
        return list(self._theo)

    def __repr__(self) -> str:
        """Mo ta ngan cua doi tuong.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta.

        Ngoai le:
            Khong co.
        """
        return f"BoTongHop(theo={self.theo})"

    def tinh(self, df: pd.DataFrame) -> pd.DataFrame:
        """Tinh so series, trung vi, Q1, Q3 cua diem va trung vi so phieu theo nhom.

        Tham so:
            df: bang du lieu da lam sach.

        Tra ve:
            Bang moi, moi dong la mot nhom.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
            LoiDuLieu: khi cot nhom chua danh sach.
        """
        for ten in self.theo:
            if ten in df.columns and df[ten].map(lambda x: isinstance(x, list)).any():
                raise LoiDuLieu(f"Khong nhom duoc theo cot chua danh sach: {ten}")
        _kiem_tra_cot(df, [*self.theo, "diem_imdb", "so_phieu"])
        cot = [*self.theo, "so_series", "diem_trung_vi", "diem_q1", "diem_q3",
               "so_phieu_trung_vi"]
        if df.empty:
            return pd.DataFrame(columns=cot)
        df = df.assign(diem_imdb=pd.to_numeric(df["diem_imdb"], errors="coerce"),
                       so_phieu=pd.to_numeric(df["so_phieu"], errors="coerce"))
        nhom = df.groupby(self.theo, dropna=False)
        ket_qua = pd.DataFrame({
            "so_series": nhom.size(),
            "diem_trung_vi": nhom["diem_imdb"].median(),
            "diem_q1": nhom["diem_imdb"].quantile(0.25),
            "diem_q3": nhom["diem_imdb"].quantile(0.75),
            "so_phieu_trung_vi": nhom["so_phieu"].median(),
        })
        return ket_qua.reset_index()[cot]

    def ty_trong(self, df: pd.DataFrame, cot: str) -> pd.DataFrame:
        """Tinh ty trong (%) tung gia tri cua `cot` trong moi nhom.

        Vi du theo=["thu", "nhom_gio"], cot="loai_mang": moi khung co bao nhieu phan tram
        series thuoc mang quang ba, bao nhieu phan tram thuoc mang cap.

        Tham so:
            df: bang du lieu, moi dong mot don vi dem (vi du mot series trong mot khung).
            cot: ten cot danh muc can tinh ty trong.

        Tra ve:
            Bang moi dong la mot nhom: cac cot nhom, so_series, va mot cot pct_<gia tri>
            cho moi gia tri cua `cot`.

        Ngoai le:
            ThieuCotError: khi thieu cot nhom hoac `cot`.
        """
        _kiem_tra_cot(df, [*self.theo, cot])
        if df.empty:
            return pd.DataFrame(columns=[*self.theo, "so_series"])
        bang = pd.crosstab([df[ten] for ten in self.theo], df[cot])
        ty_le = bang.div(bang.sum(axis=1), axis=0).mul(100).round(2)
        ty_le.columns = [f"pct_{gia_tri}" for gia_tri in ty_le.columns]
        ty_le.insert(0, "so_series", bang.sum(axis=1))
        return ty_le.reset_index()


# ---------------------------------------------------------------- ham cong khai
def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach.
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem so series, trung vi, Q1, Q3 cua diem IMDb va
        trung vi so phieu.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` hoac cot diem_imdb, so_phieu khong co.
        LoiDuLieu: khi `theo` khong hop le.
    """
    return BoTongHop(theo).tinh(df)


def tao_cac_bang(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> dict[str, pd.DataFrame]:
    """Tao cac bang ket qua de chay.py ghi vao ket_qua/bang.

    Tham so:
        df: bang da lam sach.
        cau_hinh: CauHinh; neu None thi doc cau_hinh.yaml mac dinh.

    Tra ve:
        Tu dien ten bang -> DataFrame: thong_ke_theo_khung, thong_ke_theo_loai_mang,
        thong_ke_theo_the_loai, vuot_troi_theo_khung, vuot_troi_theo_khung_va_loai_mang,
        ty_trong_loai_mang_theo_khung, nhom_the_loai_loai_mang, loc_pham_vi; them
        do_vung_doi_nguong_mau khi cau hinh co cac_nguong_mau_thu, va do_vung_bo_tung_mang
        khi cau hinh co cot_ten_mang va so_mang_bo_thu.

    Ngoai le:
        ThieuCotError: khi bang thieu cot can thiet.
    """
    series, khung, tham_so, nhat_ky = _chuan_bi(df, cau_hinh)
    the_loai = _tach_the_loai(series).merge(
        series[["ma_tvmaze", "diem_imdb", "so_phieu"]], on="ma_tvmaze")
    chi_so = ChiSoVuotTroi(tham_so["nguong_nhom_nho"])
    bang = {
        "thong_ke_theo_khung": tong_hop(khung, ["thu", "nhom_gio"]),
        "thong_ke_theo_loai_mang": tong_hop(series, ["loai_mang"]),
        "thong_ke_theo_the_loai": tong_hop(the_loai, ["the_loai"]),
        "vuot_troi_theo_khung": chi_so.bang_khung(series, khung, tham_so),
        "vuot_troi_theo_khung_va_loai_mang":
            chi_so.bang_khung_theo_loai_mang(series, khung, tham_so),
        "ty_trong_loai_mang_theo_khung":
            BoTongHop(["thu", "nhom_gio"]).ty_trong(khung, "loai_mang"),
        "nhom_the_loai_loai_mang": chi_so.bang_nhom_the_loai(series),
        "loc_pham_vi": pd.DataFrame({"buoc": list(nhat_ky), "so_dong": list(nhat_ky.values())}),
    }
    do_vung = KiemTraDoVung(chi_so, tham_so)
    if "cac_nguong_mau_thu" in tham_so:
        bang["do_vung_doi_nguong_mau"] = do_vung.doi_nguong_mau(
            series, khung, tham_so["cac_nguong_mau_thu"])
    if "cot_ten_mang" in tham_so:
        bang["do_vung_bo_tung_mang"] = do_vung.bo_tung_mang(
            series, khung, tham_so["cot_ten_mang"], tham_so["so_mang_bo_thu"])
    return bang


class KiemTraDoVung:
    """Kiem tra khung dan dau co con dung dau khi doi nguong mau hoac bo bot mot mang."""

    def __init__(self, chi_so: ChiSoVuotTroi, tham_so: dict) -> None:
        """Khoi tao voi bo tinh chi so va tham so phan tich.

        Tham so:
            chi_so: doi tuong ChiSoVuotTroi dung de tinh lai bang vuot troi.
            tham_so: tu CauHinh.cau_hinh_phan_tich.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._chi_so = chi_so
        self._tham_so = dict(tham_so)

    def __repr__(self) -> str:
        """Mo ta ngan cua doi tuong.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta.

        Ngoai le:
            Khong co.
        """
        return f"KiemTraDoVung(nguong_nhom_nho={self._chi_so.nguong_nhom_nho})"

    @staticmethod
    def _dan_dau(bang: pd.DataFrame, chi_so: str) -> pd.Series | None:
        """Dong co trung vi khung cao nhat trong cac khung du mau, None neu khong co."""
        phan = bang[(bang["chi_so"] == chi_so) & bang["du_mau"]]
        if phan.empty:
            return None
        return phan.sort_values(["trung_vi_khung", "so_series"], ascending=False).iloc[0]

    def _mot_dong(self, nhan: str, series: pd.DataFrame, khung: pd.DataFrame,
                  tham_so: dict) -> dict[str, object]:
        """Tinh lai bang vuot troi va tom tat khung dan dau cua tung chi so thanh mot dong."""
        bang = self._chi_so.bang_khung(series, khung, tham_so)
        dong: dict[str, object] = {"truong_hop": nhan, "so_series": int(len(series))}
        for chi_so in CHI_SO:
            dau = self._dan_dau(bang, chi_so)
            dong[f"khung_dan_dau_{chi_so}"] = (None if dau is None
                                               else f"{dau['thu']} {int(dau['nhom_gio'])}h")
            dong[f"vuot_troi_tho_{chi_so}"] = None if dau is None else dau["vuot_troi_tho"]
            dong[f"ty_le_con_lai_pct_{chi_so}"] = (None if dau is None
                                                   else dau["ty_le_con_lai_pct"])
        return dong

    def doi_nguong_mau(self, series: pd.DataFrame, khung: pd.DataFrame,
                       cac_nguong: list[int]) -> pd.DataFrame:
        """Tim lai khung dan dau voi nhieu muc so_show_toi_thieu khac nhau.

        Tham so:
            series: moi dong mot series.
            khung: moi dong mot (series, thu, nhom_gio).
            cac_nguong: cac gia tri so_show_toi_thieu can thu.

        Tra ve:
            Bang moi dong mot nguong: khung dan dau, vuot troi tho va ty le con lai cua tung
            chi so.

        Ngoai le:
            ThieuCotError: khi thieu cot can thiet.
        """
        dong = [self._mot_dong(f"so_show_toi_thieu={nguong}", series, khung,
                               {**self._tham_so, "so_show_toi_thieu": nguong})
                for nguong in cac_nguong]
        return pd.DataFrame(dong)

    def bo_tung_mang(self, series: pd.DataFrame, khung: pd.DataFrame, cot_mang: str,
                     so_mang: int) -> pd.DataFrame:
        """Bo lan luot tung mang co nhieu series nhat o khung dan dau roi tinh lai.

        Neu bo mot mang (vi du mot kenh cap tra phi) ma khung dan dau doi ngay, thi loi the
        cua khung phan lon den tu mang do chu khong tu khung gio.

        Tham so:
            series: moi dong mot series, co cot cot_mang.
            khung: moi dong mot (series, thu, nhom_gio), co cot cot_mang.
            cot_mang: ten cot chua ten mang phat song.
            so_mang: so mang dong gop nhieu series nhat o khung dan dau can thu bo.

        Tra ve:
            Bang dong dau la truong hop day du, moi dong sau la truong hop bo mot mang.

        Ngoai le:
            ThieuCotError: khi thieu cot cot_mang.
        """
        _kiem_tra_cot(series, [cot_mang])
        _kiem_tra_cot(khung, [cot_mang])
        bang = self._chi_so.bang_khung(series, khung, self._tham_so)
        dong = [self._mot_dong("day_du", series, khung, self._tham_so)]
        dau = self._dan_dau(bang, CHI_SO[0])
        if dau is None:
            return pd.DataFrame(dong)
        trong_khung = khung[(khung["thu"] == dau["thu"])
                            & (khung["nhom_gio"] == dau["nhom_gio"])]
        for mang in trong_khung[cot_mang].value_counts().head(so_mang).index:
            giu = series[cot_mang] != mang
            dong.append(self._mot_dong(f"bo_{mang}", series[giu],
                                       khung[khung[cot_mang] != mang], self._tham_so))
        return pd.DataFrame(dong)


class PhanTichKhungGio:
    """Tra loi cau hoi khung ngay-gio nao co series scripted an khach nhat."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khoi tao voi cau hinh va bo tinh chi so vuot troi.

        Tham so:
            cau_hinh: doi tuong CauHinh chua cac nguong phan tich.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._cau_hinh = cau_hinh
        self._chi_so = ChiSoVuotTroi(cau_hinh.cau_hinh_phan_tich["nguong_nhom_nho"])

    @property
    def so_show_toi_thieu(self) -> int:
        """So series toi thieu de mot khung duoc xet.

        Tham so:
            Khong co.

        Tra ve:
            Nguong lay tu cau hinh.

        Ngoai le:
            Khong co.
        """
        return self._cau_hinh.cau_hinh_phan_tich["so_show_toi_thieu"]

    def __repr__(self) -> str:
        """Mo ta ngan cua doi tuong.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta.

        Ngoai le:
            Khong co.
        """
        return f"PhanTichKhungGio(so_show_toi_thieu={self.so_show_toi_thieu})"

    @staticmethod
    def _nhan_khung(thu: str, nhom_gio: int, do_rong: int) -> str:
        """Tao nhan de doc cho mot khung, vi du 'Thursday 21h-22h'.

        Tham so:
            thu: ten thu trong tuan.
            nhom_gio: gio bat dau cua nhom.
            do_rong: so gio moi nhom.

        Tra ve:
            Chuoi nhan khung.

        Ngoai le:
            Khong co.
        """
        return f"{thu} {nhom_gio}h-{nhom_gio + do_rong}h"

    def _khung_dan_dau(self, bang: pd.DataFrame, khung: pd.DataFrame, chi_so: str,
                       cot_goc: str, ten: str) -> dict[str, object]:
        """Lay khung co trung vi tho cao nhat (trong cac khung du mau) va muc con lai.

        Tham so:
            bang: bang vuot troi theo khung.
            khung: moi dong mot (series, thu, nhom_gio), dung de tinh trung vi tren thang goc.
            chi_so: ten chi so can xet (dung de xep hang).
            cot_goc: cot tren thang goc de bao cao trung vi (diem_imdb hoac so_phieu).
            ten: phan ten dung de dat khoa ket qua.

        Tra ve:
            Tu dien 6 khoa: khung, trung vi cua khung, so series, vuot troi tho, vuot troi
            dieu chinh, ty le con lai (%). Gia tri None neu khong co khung nao du mau.

        Ngoai le:
            Khong co.
        """
        khoa = (f"khung_{ten}_cao_nhat", f"trung_vi_{ten}_khung_cao_nhat",
                f"so_series_khung_{ten}_cao_nhat", f"vuot_troi_tho_{ten}",
                f"vuot_troi_dieu_chinh_{ten}", f"ty_le_con_lai_{ten}_pct")
        phan = bang[(bang["chi_so"] == chi_so) & bang["du_mau"]]
        if phan.empty:
            return dict.fromkeys(khoa)
        dong = phan.sort_values(["trung_vi_khung", "so_series"], ascending=False).iloc[0]
        do_rong = self._cau_hinh.cau_hinh_phan_tich["do_rong_nhom_gio"]
        ty_le = dong["ty_le_con_lai_pct"]
        trong_khung = khung[(khung["thu"] == dong["thu"]) & (khung["nhom_gio"] == dong["nhom_gio"])]
        gia_tri = (self._nhan_khung(dong["thu"], int(dong["nhom_gio"]), do_rong),
                   round(self._chi_so.trung_vi(trong_khung[cot_goc]), 4), int(dong["so_series"]),
                   round(float(dong["vuot_troi_tho"]), 4),
                   round(float(dong["vuot_troi_dieu_chinh"]), 4),
                   None if pd.isna(ty_le) else round(float(ty_le), 2))
        return dict(zip(khoa, gia_tri))

    def tra_loi(self, df: pd.DataFrame) -> dict[str, object]:
        """Loc du lieu, tinh bang vuot troi, chon khung dan dau va muc vuot troi con lai.

        Tham so:
            df: bang da lam sach.

        Tra ve:
            Tu dien ket qua phan tich.

        Ngoai le:
            ThieuCotError: khi bang thieu cot can thiet.
        """
        series, khung, tham_so, _ = _chuan_bi(df, self._cau_hinh)
        bang = self._chi_so.bang_khung(series, khung, tham_so)
        diem = self._khung_dan_dau(bang, khung, "diem_imdb", "diem_imdb", "diem")
        phieu = self._khung_dan_dau(bang, khung, "log_so_phieu", "so_phieu", "so_phieu")
        cua_diem = bang[bang["chi_so"] == CHI_SO[0]]
        return {
            "so_series_phan_tich": int(len(series)),
            "so_khung": int(len(cua_diem)),
            "so_khung_du_mau": int(cua_diem["du_mau"].sum()),
            "moc_chung_diem": round(self._chi_so.trung_vi(series["diem_imdb"]), 4)
            if len(series) else None,
            "moc_chung_so_phieu": round(self._chi_so.trung_vi(series["so_phieu"]))
            if len(series) else None,
            **diem,
            **phieu,
            "vuot_troi_tho_so_phieu_pct":
                self._chi_so.doi_log_sang_phan_tram(phieu["vuot_troi_tho_so_phieu"]),
            "vuot_troi_dieu_chinh_so_phieu_pct":
                self._chi_so.doi_log_sang_phan_tram(phieu["vuot_troi_dieu_chinh_so_phieu"]),
            "cung_mot_khung_dan_dau":
                diem["khung_diem_cao_nhat"] is not None
                and diem["khung_diem_cao_nhat"] == phieu["khung_so_phieu_cao_nhat"],
        }


def tra_loi_cau_hoi(df: pd.DataFrame, *, cau_hinh: CauHinh | None = None) -> dict[str, object]:
    """Tra loi cau hoi: khung ngay-gio nao co series scripted an khach nhat.

    Tham so:
        df: bang da lam sach.

    Tra ve:
        Tu dien: so series, so khung, moc chung; voi moi chi so (diem, so_phieu): khung co
        trung vi cao nhat trong cac khung du mau, vuot troi tho, vuot troi dieu chinh theo
        the loai x loai mang, va ty le con lai (%); None neu khong co khung nao du mau.

    Ngoai le:
        ThieuCotError: khi bang thieu cot can thiet.
    """
    return PhanTichKhungGio(cau_hinh or CauHinh.mac_dinh()).tra_loi(df)
