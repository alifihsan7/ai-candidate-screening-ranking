"""
Kamus singkatan kampus untuk isi awal Daftar Kampus (src/storage/campuses.py).

Pencocokan kampus dengan daftar tier dilakukan model AI (Jev), bukan kode (Rule 4.6).
Pencocok berbasis kode yang dulu ada di sini dipakai mesin penilaian lama dan sudah dihapus.
"""

from __future__ import annotations

# Kamus Akronim & Sinonim Perguruan Tinggi Terkemuka Indonesia
ACRONYM_DICTIONARY: dict[str, str] = {
    # Top Tier & PTN Otonom
    "ui": "universitas indonesia",
    "univ indonesia": "universitas indonesia",
    "itb": "institut teknologi bandung",
    "ugm": "universitas gadjah mada",
    "its": "institut teknologi sepuluh nopember",
    "ipb": "institut pertanian bogor",
    "ipb university": "institut pertanian bogor",
    "unpad": "universitas padjadjaran",
    "undip": "universitas diponegoro",
    "unair": "universitas airlangga",
    "ub": "universitas brawijaya",
    "unibraw": "universitas brawijaya",
    "uns": "universitas sebelas maret",
    "upi": "universitas pendidikan indonesia",
    "usu": "universitas sumatera utara",
    "unhas": "universitas hasanuddin",
    "unand": "universitas andalas",
    "uny": "universitas negeri yogyakarta",
    "unj": "universitas negeri jakarta",
    "unesa": "universitas negeri surabaya",
    "unila": "universitas lampung",
    "unri": "universitas riau",
    "unp": "universitas negeri padang",
    "unsoed": "universitas jenderal soedirman",
    "upn": "universitas pembangunan nasional veteran",
    "upnvj": "universitas pembangunan nasional veteran jakarta",
    "upnyk": "universitas pembangunan nasional veteran yogyakarta",
    "upn veteran": "universitas pembangunan nasional veteran",

    # Perguruan Tinggi Swasta Unggulan
    "binus": "universitas bina nusantara",
    "binus university": "universitas bina nusantara",
    "telkom": "universitas telkom",
    "telkom university": "universitas telkom",
    "tel-u": "universitas telkom",
    "tel u": "universitas telkom",
    "univ telkom": "universitas telkom",
    "trisakti": "universitas trisakti",
    "atmajaya": "universitas katolik indonesia atma jaya",
    "atma jaya": "universitas katolik indonesia atma jaya",
    "unika atma jaya": "universitas katolik indonesia atma jaya",
    "uajy": "universitas atma jaya yogyakarta",
    "parahyangan": "universitas katolik parahyangan",
    "unpar": "universitas katolik parahyangan",
    "tarumanagara": "universitas tarumanagara",
    "untar": "universitas tarumanagara",
    "gunadarma": "universitas gunadarma",
    "gundar": "universitas gunadarma",
    "mercubuana": "universitas mercu buana",
    "mercu buana": "universitas mercu buana",
    "umb": "universitas mercu buana",
    "uai": "universitas al azhar indonesia",
    "umn": "universitas multimedia nusantara",
    "prasetiya mulya": "universitas prasetiya mulya",
    "prasmul": "universitas prasetiya mulya",
    "president university": "president university",
    "presuniv": "president university",

    # Politeknik Negeri
    "polban": "politeknik negeri bandung",
    "pnj": "politeknik negeri jakarta",
    "pens": "politeknik elektronika negeri surabaya",
    "polinema": "politeknik negeri malang",
    "polije": "politeknik negeri jember",
    "polines": "politeknik negeri semarang",

    # UIN / IAIN
    "uin jakarta": "universitas islam negeri syarif hidayatullah jakarta",
    "uin syarif hidayatullah": "universitas islam negeri syarif hidayatullah jakarta",
    "uin suka": "universitas islam negeri sunan kalijaga yogyakarta",
    "uin sunan kalijaga": "universitas islam negeri sunan kalijaga yogyakarta",
}
