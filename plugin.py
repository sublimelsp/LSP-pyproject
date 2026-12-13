from __future__ import annotations

from LSP.plugin import IsApplicableContext
from LSP.plugin import LspPlugin
from LSP.plugin import OnPreStartContext
from lsp_utils import download_and_extract_github_asset
from lsp_utils import InstallDirectory
from lsp_utils import PlatformAssets
from lsp_utils import select_platform_asset
from pathlib import Path
from typing import final
from typing_extensions import override
import re
import shutil
import sublime

TAG = "0.1.3"
REPOSITORY = "terror/pyproject"
ASSETS: PlatformAssets = {
    "linux-arm64": f"pyproject-{TAG}-aarch64-unknown-linux-gnu.tar.gz",
    "linux-x64": f"pyproject-{TAG}-x86_64-unknown-linux-gnu.tar.gz",
    "osx-arm64": f"pyproject-{TAG}-aarch64-apple-darwin.tar.gz",
    "osx-x64": f"pyproject-{TAG}-x86_64-apple-darwin.tar.gz",
    "windows-arm64": f"pyproject-{TAG}-aarch64-pc-windows-msvc.zip",
    "windows-x64": f"pyproject-{TAG}-x86_64-pc-windows-msvc.zip",
}
BINARY = "pyproject.exe" if sublime.platform() == "windows" else "pyproject"


@final
class LspPyproject(LspPlugin):

    @classmethod
    @override
    def on_pre_start_async(cls, context: OnPreStartContext) -> None:
        asset = select_platform_asset(ASSETS)
        install_dir = InstallDirectory(cls.plugin_storage_path, "server", TAG, asset)
        server_dir = install_dir.install(
            lambda path: download_and_extract_github_asset(REPOSITORY, TAG, asset, path, executables=[BINARY])
        )
        cls.remove_legacy_installation()
        context.variables["server_path"] = str(server_dir / BINARY)

    @classmethod
    @override
    def is_applicable_async(cls, context: IsApplicableContext) -> bool:
        is_applicable = super().is_applicable_async(context)
        return is_applicable and bool(filename := context.view.file_name()) and Path(filename).name == 'pyproject.toml'

    @classmethod
    def remove_legacy_installation(cls) -> None:
        """Remove the server that previous releases extracted directly into the package storage."""
        storage_path = cls.plugin_storage_path
        version_file = storage_path / "VERSION"
        if not version_file.is_file():
            return
        install_dir_pattern = re.compile(r"server-[0-9a-f]{8}")
        removed_all = True
        for path in storage_path.iterdir():
            if path == version_file or install_dir_pattern.fullmatch(path.name):
                continue
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except OSError:
                removed_all = False
        # The VERSION file goes last, so that files still locked by a running server (on Windows) are retried on the
        # next start.
        if removed_all:
            version_file.unlink()


def plugin_loaded() -> None:
    LspPyproject.register()


def plugin_unloaded() -> None:
    LspPyproject.unregister()
