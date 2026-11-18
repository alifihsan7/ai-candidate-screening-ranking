"""
Perintah admin dari terminal server.

    python -m src.cli create-user --username nama --role admin [--name "Nama Tampilan"]
    python -m src.cli reset-password --username nama

Kata sandi diminta secara interaktif (tidak tampil dan tidak masuk riwayat shell),
atau dibaca dari stdin dengan --password-stdin untuk skrip.
"""

from __future__ import annotations

import argparse
import getpass
import sys

from src.auth.passwords import MIN_PASSWORD_LENGTH, hash_password
from src.auth.store import ROLES, MemoryAuthStore, auth_store


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        password = sys.stdin.readline().rstrip("\n")
    else:
        password = getpass.getpass("Kata sandi: ")
        if password != getpass.getpass("Ulangi kata sandi: "):
            sys.exit("Kata sandi tidak sama.")
    if len(password) < MIN_PASSWORD_LENGTH:
        sys.exit(f"Kata sandi minimal {MIN_PASSWORD_LENGTH} karakter.")
    return password


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m src.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create-user", help="Buat akun HR atau admin (aksesnya sama; peran hanya label)")
    create.add_argument("--username", required=True)
    create.add_argument("--role", choices=ROLES, required=True)
    create.add_argument("--name", default="")
    create.add_argument("--password-stdin", action="store_true")

    reset = sub.add_parser("reset-password", help="Ganti kata sandi; semua sesi akun itu keluar")
    reset.add_argument("--username", required=True)
    reset.add_argument("--password-stdin", action="store_true")

    args = parser.parse_args(argv)
    if isinstance(auth_store, MemoryAuthStore):
        sys.exit("DATABASE_URL belum diisi; akun di memori akan hilang. Jalankan dengan .env produksi.")

    if args.command == "create-user":
        password = _read_password(args.password_stdin)
        try:
            user = auth_store.create_user(args.username.strip(), hash_password(password), args.role, args.name)
        except ValueError as exc:
            sys.exit(str(exc))
        print(f"Akun '{user.username}' ({user.role}) dibuat.")
    elif args.command == "reset-password":
        password = _read_password(args.password_stdin)
        if not auth_store.set_password(args.username.strip(), hash_password(password)):
            sys.exit(f"Akun '{args.username}' tidak ditemukan.")
        print(f"Kata sandi '{args.username}' diganti; semua sesinya sudah keluar.")


if __name__ == "__main__":
    main()
