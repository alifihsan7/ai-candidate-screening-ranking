"""Login sebagai HR di uji API (penyimpanan memori)."""

from src.auth.passwords import hash_password
from src.auth.store import auth_store

TEST_HR_USERNAME = "hr.uji"
TEST_HR_PASSWORD = "sandi-uji-panjang"


def ensure_user(username: str = TEST_HR_USERNAME, password: str = TEST_HR_PASSWORD, role: str = "hr") -> None:
    if auth_store.get_by_username(username) is None:
        auth_store.create_user(username, hash_password(password), role)


def login_as_hr(client) -> None:
    ensure_user()
    res = client.post("/api/v1/auth/login", json={"username": TEST_HR_USERNAME, "password": TEST_HR_PASSWORD})
    assert res.status_code == 200, res.text


TEST_APPLICANT_PASSWORD = "SandiPelamar8"
_applicant_seq = iter(range(1, 1_000_000))


def login_as_applicant(client) -> None:
    from src.applicants.routes import CONSENT_VERSION

    """Daftarkan akun pelamar baru (email unik) dan masuk di klien ini. Melamar wajib punya akun."""
    email = f"pelamar.uji{next(_applicant_seq)}@contoh.test"
    res = client.post(
        "/api/v1/applicant/register",
        json={"full_name": "Pelamar Uji", "email": email, "password": TEST_APPLICANT_PASSWORD, "consent": True, "consent_version": CONSENT_VERSION},
    )
    assert res.status_code == 201, res.text
