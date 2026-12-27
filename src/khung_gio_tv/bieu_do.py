"""Ve bieu do cho cau hoi: khung ngay-gio nao co series scripted an khach nhat."""

from abc import ABC, abstractmethod
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu
from .phan_tich import THU_TRONG_TUAN, ChiSoVuotTroi, _chuan_bi, loc_pham_vi

TEN_THU = dict(zip(THU_TRONG_TUAN, ("Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6",
                                    "Thứ 7", "Chủ nhật")))
CUOI_TUAN = ("Saturday", "Sunday")
# Bang mau Okabe-Ito, than thien voi nguoi mu mau
MAU = ("#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#999999")
MAU_NHAN = "#D55E00"  # mau nhan manh khung dan dau theo so phieu
MAU_NEN = "#BDBDBD"
NGUON = "Nguồn: TVmaze và IMDb; series scripted trên truyền hình Mỹ."
KIEU = {"axes.facecolor": "#FBFAF7", "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlepad": 12,
        "axes.axisbelow": True, "grid.linestyle": "--", "grid.alpha": 0.5,
        "legend.frameon": False}


def _nhan_manh_truc(truc: plt.Axes, ten: str) -> None:
    """To dam va doi mau nhan truc tung cua khung can nhan manh.

    Tham so:
        truc: o ve co nhan truc tung la ten khung.
        ten: ten khung can nhan manh.

    Tra ve:
        None.

    Ngoai le:
        Khong co.
    """
    for nhan in truc.get_yticklabels():
        if nhan.get_text() == ten:
            nhan.set_color(MAU_NHAN)
            nhan.set_fontweight("bold")


def _ten_khung(thu: str, gio: int) -> str:
    """Nhan de doc cua mot khung, vd 'Thứ 2 21h'."""
    return f"{TEN_THU[thu]} {gio}h"


def _luu(hinh: plt.Figure, thu_muc_ra: Path, ten: str, dpi: int) -> Path:
    """Luu hinh thanh png trong thu_muc_ra roi dong hinh."""
    tep = thu_muc_ra / ten
    try:
        hinh.text(0.01, -0.02, NGUON, fontsize=8, color="#555555")
        hinh.savefig(tep, dpi=dpi, bbox_inches="tight")
    finally:
        plt.close(hinh)
    return tep


def _kiem_tra_du_lieu(df: pd.DataFrame, cau_hinh: CauHinh) -> None:
    """Bao loi ro rang neu bang rong hoac khong con series nao sau khi loc."""
    if df.empty:
        raise LoiDuLieu("Khong ve duoc bieu do: bang du lieu rong")
    if loc_pham_vi(df, cau_hinh)[0].empty:
        raise LoiDuLieu("Khong ve duoc bieu do: khong con series nao sau khi loc pham vi")


class BieuDo(ABC):
    """Mot bieu do: biet ten tep va cach ve."""

    @property
    @abstractmethod
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """

    @abstractmethod
    def ve(self) -> plt.Figure:
        """Ve va tra ve hinh, chua luu.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """

    def __repr__(self) -> str:
        """Mo ta ngan cua doi tuong.

        Tham so:
            Khong co.

        Tra ve:
            Ten lop va ten tep.

        Ngoai le:
            Khong co.
        """
        return f"{type(self).__name__}({self.ten_tep!r})"


class BieuDoNhiet(BieuDo):
    """h1: heatmap vuot troi dieu chinh theo thu va nhom gio."""

    def __init__(self, bang: pd.DataFrame, khung: pd.DataFrame, toi_thieu: int,
                 noi_bat: tuple[str, int]) -> None:
        """Nhan du lieu can ve.

        Tham so:
            noi_bat: (thu, nhom_gio) dan dau theo so phieu.
            bang: bang vuot troi theo khung cua diem IMDb.
            khung: moi dong la mot (series, thu, nhom_gio).
            toi_thieu: so series toi thieu cua mot khung.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._bang = bang
        self._khung = khung
        self._toi_thieu = toi_thieu
        self._noi_bat = noi_bat

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua heatmap.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """
        return "h1_nhiet_khung_gio.png"

    def ve(self) -> plt.Figure:
        """Ve heatmap, o mau la vuot troi, so trong o la so series.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """
        cac_gio = sorted(self._bang["nhom_gio"].unique())  # bo cac gio khong khung nao du series
        so_series = (self._khung.groupby(["thu", "nhom_gio"]).size().unstack()
                     .reindex(index=THU_TRONG_TUAN, columns=cac_gio).fillna(0))
        gia_tri = (self._bang.pivot(index="thu", columns="nhom_gio",
                                    values="vuot_troi_dieu_chinh")
                   .reindex(index=THU_TRONG_TUAN, columns=cac_gio).to_numpy(dtype=float))
        bien = max(float(np.nanmax(np.abs(gia_tri))), 0.1)  # thang mau doi xung quanh 0

        hinh, truc = plt.subplots(figsize=(max(9, 1.1 * len(cac_gio) + 3), 6))
        bang_mau = plt.get_cmap("RdBu_r").with_extremes(bad="#CCCCCC")
        anh = truc.imshow(np.ma.masked_invalid(gia_tri), cmap=bang_mau, vmin=-bien, vmax=bien,
                          aspect="auto")
        for i, thu in enumerate(THU_TRONG_TUAN):
            for j, gio in enumerate(cac_gio):
                n = int(so_series.loc[thu, gio])
                if n:
                    dam = abs(gia_tri[i, j]) > 0.6 * bien  # NaN cho ket qua False
                    chu = str(n) if np.isnan(gia_tri[i, j]) else f"{gia_tri[i, j]:+.2f}\n{n}"
                    truc.text(j, i, chu, ha="center", va="center", fontsize=8,
                              color="white" if dam else "black")
        truc.set_xticks(range(len(cac_gio)), [f"{g}h" for g in cac_gio])
        truc.set_yticks(range(len(THU_TRONG_TUAN)), [TEN_THU[t] for t in THU_TRONG_TUAN])
        truc.set_xlabel("Nhóm giờ phát sóng (giờ)")
        truc.set_ylabel("Thứ trong tuần")
        thu_nb, gio_nb = self._noi_bat
        if gio_nb in cac_gio:
            truc.add_patch(plt.Rectangle(
                (cac_gio.index(gio_nb) - 0.5, THU_TRONG_TUAN.index(thu_nb) - 0.5), 1, 1,
                fill=False, edgecolor="black", linewidth=3))
        truc.set_title(f"Điểm sau điều chỉnh; ô viền đậm ({_ten_khung(thu_nb, gio_nb)}) "
                       "dẫn đầu về số phiếu\n"
                       f"Trong ô: điểm vượt trội và số series; xám: dưới {self._toi_thieu}")
        hinh.colorbar(anh, ax=truc, label="Vượt trội điều chỉnh (điểm IMDb)")
        return hinh


class BieuDoThoVaDieuChinh(BieuDo):
    """h2: so sanh vuot troi tho va da dieu chinh cua cac khung dan dau."""

    def __init__(self, top: pd.DataFrame, noi_bat: tuple[str, int]) -> None:
        """Nhan du lieu can ve.

        Tham so:
            noi_bat: (thu, nhom_gio) dan dau theo so phieu.
            top: cac khung dan dau, co cot ten.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._top = top
        self._noi_bat = noi_bat

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """
        return "h2_tho_va_dieu_chinh.png"

    def ve(self) -> plt.Figure:
        """Ve bieu do dumbbell, moi khung mot hang.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """
        top = self._top
        hinh, truc = plt.subplots(figsize=(10, 0.6 * len(top) + 2))
        y = np.arange(len(top))
        truc.hlines(y, top["vuot_troi_tho"], top["vuot_troi_dieu_chinh"], color=MAU_NEN,
                    linewidth=3)
        truc.scatter(top["vuot_troi_tho"], y, s=170, facecolors="none",
                     edgecolors=MAU[1], linewidths=2, label="Thô", zorder=3)
        truc.scatter(top["vuot_troi_dieu_chinh"], y, color=MAU[0], s=45, marker="D",
                     label="Đã điều chỉnh", zorder=3)
        truc.axvline(0, color="black", linewidth=1, linestyle="--")
        for i, v in enumerate(top["vuot_troi_dieu_chinh"]):
            truc.annotate(f"{v:+.2f}", (v, i), xytext=(0, 8), textcoords="offset points",
                          ha="center", fontsize=9, color=MAU[0])
        truc.set_yticks(y, top["ten"])
        _nhan_manh_truc(truc, _ten_khung(*self._noi_bat))
        truc.grid(axis="x")
        truc.margins(y=0.08)
        truc.invert_yaxis()
        truc.set_xlabel("Vượt trội so với mốc chung (điểm IMDb)")
        truc.set_ylabel("Khung phát sóng")
        # Nhieu khung co the dong hang dau, nen tieu de phai neu du cac khung do
        dong_dau = np.isclose(top["vuot_troi_tho"], top["vuot_troi_tho"].iloc[0])
        truc.set_title(f"{' và '.join(top.loc[dong_dau, 'ten'])} có điểm trung vị cao nhất\n"
                       "Chấm thoi là phần vượt trội còn lại sau điều chỉnh")
        truc.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
        return hinh


class BieuDoCoCauMang(BieuDo):
    """h3: co cau loai mang cua tung khung dan dau."""

    def __init__(self, top: pd.DataFrame, khung: pd.DataFrame,
                 noi_bat: tuple[str, int]) -> None:
        """Nhan du lieu can ve.

        Tham so:
            noi_bat: (thu, nhom_gio) dan dau theo so phieu.
            top: cac khung dan dau, co cot ten.
            khung: moi dong la mot (series, thu, nhom_gio).

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._top = top
        self._khung = khung
        self._noi_bat = noi_bat

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """
        return "h3_co_cau_mang.png"

    def ve(self) -> plt.Figure:
        """Ve cot chong 100 phan tram theo loai mang.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """
        top, khung = self._top, self._khung
        dem = pd.crosstab([khung["thu"], khung["nhom_gio"]], khung["loai_mang"])
        dem = dem.reindex(pd.MultiIndex.from_frame(top[["thu", "nhom_gio"]]))
        ti_le = dem.div(dem.sum(axis=1), axis=0) * 100
        hinh, truc = plt.subplots(figsize=(10, 0.6 * len(top) + 2))
        y = np.arange(len(top))
        trai = np.zeros(len(top))
        for i, loai in enumerate(ti_le.columns):
            rong = ti_le[loai].to_numpy()
            truc.barh(y, rong, left=trai, color=MAU[i % len(MAU)], label=str(loai),
                      edgecolor="white")
            for j, v in enumerate(rong):
                if v >= 8:
                    truc.text(trai[j] + v / 2, j, f"{v:.0f}%", ha="center", va="center",
                              fontsize=9, color="white" if i % len(MAU) == 0 else "black")
            trai += rong
        truc.set_yticks(y, top["ten"])
        _nhan_manh_truc(truc, _ten_khung(*self._noi_bat))
        truc.invert_yaxis()
        truc.set_xlim(0, 100)
        truc.set_xlabel("Tỉ lệ series (%)")
        truc.set_ylabel("Khung phát sóng")
        truc.set_title(f"Cơ cấu loại mạng khác nhau rõ giữa {len(top)} khung dẫn đầu")
        truc.legend(title="Loại mạng", loc="upper left", bbox_to_anchor=(1.01, 1))
        return hinh


class BieuDoDiemTheoGio(BieuDo):
    """h4: diem IMDb theo gio phat, tach ngay thuong va cuoi tuan."""

    def __init__(self, khung: pd.DataFrame, toi_thieu: int) -> None:
        """Nhan du lieu can ve.

        Tham so:
            khung: moi dong la mot (series, thu, nhom_gio).
            toi_thieu: so series toi thieu de ve mot gio.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._khung = khung
        self._toi_thieu = toi_thieu

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """
        return "h4_diem_theo_gio.png"

    def ve(self) -> plt.Figure:
        """Ve trung vi va dai Q1-Q3 theo gio.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """
        toi_thieu = self._toi_thieu
        du_lieu = self._khung.assign(cuoi_tuan=self._khung["thu"].isin(CUOI_TUAN))
        # Series phat nhieu ngay chi tinh mot lan trong moi nhom ngay
        du_lieu = du_lieu.drop_duplicates(["ma_tvmaze", "cuoi_tuan", "nhom_gio"])
        dem = du_lieu.groupby(["cuoi_tuan", "nhom_gio"]).size()
        cac_gio = sorted(dem[dem >= toi_thieu].index.get_level_values("nhom_gio").unique())
        hinh, truc = plt.subplots(figsize=(10, 5))
        for cuoi_tuan, ten, mau, dau in ((False, "Ngày thường (thứ 2–6)", MAU[0], "o"),
                                         (True, "Cuối tuần (thứ 7, CN)", MAU[1], "s")):
            nhom = du_lieu[du_lieu["cuoi_tuan"] == cuoi_tuan].groupby("nhom_gio")["diem_imdb"]
            du = nhom.size() >= toi_thieu
            q = {p: nhom.quantile(p).where(du).reindex(cac_gio).to_numpy(dtype=float)
                 for p in (0.25, 0.5, 0.75)}
            truc.plot(cac_gio, q[0.5], color=mau, marker=dau, label=f"{ten}: trung vị")
            truc.fill_between(cac_gio, q[0.25], q[0.75], color=mau, alpha=0.2,
                              label=f"{ten}: Q1–Q3")
            for g, v in zip(cac_gio, q[0.5]):
                if not np.isnan(v):
                    truc.annotate(f"{v:.1f}", (g, v), xytext=(0, -14 if not cuoi_tuan else 8),
                                  textcoords="offset points", ha="center", fontsize=9,
                                  fontweight="bold", color="black")
        truc.set_xticks(cac_gio, [f"{g}h" for g in cac_gio])
        truc.grid(axis="y")
        truc.set_xlabel("Nhóm giờ phát sóng (giờ)")
        truc.set_ylabel(f"Điểm IMDb (thang 10, trục bắt đầu từ {truc.get_ylim()[0]:.1f})")
        truc.set_title(f"Điểm IMDb theo giờ phát (chỉ vẽ giờ có từ {toi_thieu} series)")
        truc.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
        return hinh


class BieuDoDiemVaSoPhieu(BieuDo):
    """h5: phan tan diem va so phieu cua tung series."""

    def __init__(self, series: pd.DataFrame, khung: pd.DataFrame,
                 noi_bat: tuple[str, int]) -> None:
        """Nhan du lieu can ve.

        Tham so:
            series: moi dong mot series.
            khung: moi dong la mot (series, thu, nhom_gio).
            noi_bat: (thu, nhom_gio) dan dau theo so phieu.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._series = series
        self._khung = khung
        self._noi_bat = noi_bat

    @property
    def ten_tep(self) -> str:
        """Ten tep png cua bieu do.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi ten tep.

        Ngoai le:
            Khong co.
        """
        return "h5_diem_va_so_phieu.png"

    def ve(self) -> plt.Figure:
        """Ve bieu do phan tan, to noi khung dan dau.

        Tham so:
            Khong co.

        Tra ve:
            Doi tuong Figure.

        Ngoai le:
            Khong co.
        """
        series, khung = self._series, self._khung
        thu, gio = self._noi_bat
        ten_nb = _ten_khung(thu, gio)
        ma_top = khung.loc[(khung["thu"] == thu) & (khung["nhom_gio"] == gio), "ma_tvmaze"]
        thuoc_top = series["ma_tvmaze"].isin(ma_top)
        hinh, truc = plt.subplots(figsize=(10, 6))
        for mat_na, ten, mau, dau in (
                (~thuoc_top, "Các series còn lại", MAU_NEN, "o"),
                (thuoc_top, f"Khung {ten_nb}", MAU_NHAN, "D")):
            truc.scatter(series.loc[mat_na, "so_phieu"], series.loc[mat_na, "diem_imdb"],
                         s=18, alpha=0.6, color=mau, marker=dau, label=ten)
        truc.set_xscale("log")
        for gia_tri, ten, mau in (
                (series["so_phieu"].median(), "Trung vị số phiếu: tất cả", "#555555"),
                (series.loc[thuoc_top, "so_phieu"].median(), f"Trung vị số phiếu: {ten_nb}",
                 MAU_NHAN)):
            truc.axvline(gia_tri, color=mau, linestyle="--", linewidth=1.5,
                         label=f"{ten} ({gia_tri:,.0f})".replace(",", "."))
        truc.grid(axis="y")
        truc.set_xlabel("Số phiếu IMDb (phiếu, thang log)")
        truc.set_ylabel("Điểm IMDb (thang 10)")
        truc.set_title(f"Series khung {ten_nb} nằm ở đâu về số phiếu và điểm")
        truc.legend(loc="upper left", bbox_to_anchor=(1.01, 1))
        return hinh


class BoVeBieuDo:
    """Chuan bi du lieu, tao 5 bieu do va luu ra thu muc."""

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Khoi tao voi cau hinh, chua co bieu do nao.

        Tham so:
            cau_hinh: doi tuong CauHinh chua nguong phan tich va thong so ve.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._cau_hinh = cau_hinh
        self._cac_bieu_do: list[BieuDo] = []

    def __len__(self) -> int:
        """So bieu do dang chua.

        Tham so:
            Khong co.

        Tra ve:
            So luong bieu do.

        Ngoai le:
            Khong co.
        """
        return len(self._cac_bieu_do)

    def __repr__(self) -> str:
        """Mo ta ngan cua doi tuong.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi mo ta.

        Ngoai le:
            Khong co.
        """
        return f"BoVeBieuDo(so_bieu_do={len(self)})"

    def _tao_bieu_do(self, df: pd.DataFrame) -> list[BieuDo]:
        """Tinh bang vuot troi va tao cac doi tuong bieu do.

        Tham so:
            df: bang da lam sach.

        Tra ve:
            Danh sach 5 bieu do.

        Ngoai le:
            LoiDuLieu: khi bang rong hoac khong khung nao du so series.
            ThieuCotError: khi bang thieu cot can thiet.
        """
        _kiem_tra_du_lieu(df, self._cau_hinh)
        series, khung, tham_so, _ = _chuan_bi(df, self._cau_hinh)
        bang = ChiSoVuotTroi(tham_so["nguong_nhom_nho"]).bang_khung(series, khung, tham_so)
        bang = bang[bang["du_mau"]]
        theo_phieu = bang[bang["chi_so"] == "log_so_phieu"]
        bang = bang[bang["chi_so"] == "diem_imdb"]
        toi_thieu = tham_so["so_show_toi_thieu"]
        if bang.empty:
            raise LoiDuLieu(f"Khong ve duoc bieu do: khong khung nao co tu {toi_thieu} series")
        dau = theo_phieu.sort_values(["trung_vi_khung", "so_series"], ascending=False).iloc[0]
        noi_bat = (dau["thu"], int(dau["nhom_gio"]))
        top = bang.sort_values(["vuot_troi_tho", "so_series"], ascending=False).head(
            self._cau_hinh.so_khung_hien_thi)
        top = top.assign(ten=[_ten_khung(t, g) for t, g in zip(top["thu"], top["nhom_gio"])])
        return [
            BieuDoNhiet(bang, khung, toi_thieu, noi_bat),
            BieuDoThoVaDieuChinh(top, noi_bat),
            BieuDoCoCauMang(top, khung, noi_bat),
            BieuDoDiemTheoGio(khung, toi_thieu),
            BieuDoDiemVaSoPhieu(series, khung, noi_bat),
        ]

    def ve_tat_ca(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Ve va luu tat ca bieu do.

        Tham so:
            df: bang da lam sach.
            thu_muc_ra: thu muc ghi cac tep png.

        Tra ve:
            Danh sach duong dan cac tep png.

        Ngoai le:
            LoiDuLieu: khi bang rong hoac khong khung nao du so series.
            ThieuCotError: khi bang thieu cot can thiet.
        """
        self._cac_bieu_do = self._tao_bieu_do(df)
        thu_muc_ra = Path(thu_muc_ra)
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        with plt.rc_context(KIEU):
            return [_luu(bieu_do.ve(), thu_muc_ra, bieu_do.ten_tep, self._cau_hinh.dpi)
                    for bieu_do in self._cac_bieu_do]


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path, *,
               cau_hinh: CauHinh | None = None) -> list[Path]:
    """Ve 5 bieu do phuc vu cau hoi phan tich.

    Tham so:
        df: bang da lam sach.
        thu_muc_ra: thu muc ghi cac tep png.

    Tra ve:
        Danh sach duong dan 5 tep png.

    Ngoai le:
        LoiDuLieu: khi bang rong hoac khong khung nao du so series.
        ThieuCotError: khi bang thieu cot can thiet.
    """
    return BoVeBieuDo(cau_hinh or CauHinh.mac_dinh()).ve_tat_ca(df, thu_muc_ra)