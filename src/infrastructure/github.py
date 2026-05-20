import os
import stat
import shutil
import subprocess
import logging
from pathlib import Path
from typing import Optional

from ..config import Settings

logger = logging.getLogger(__name__)


class GithubService:
    """Clones and pulls a GitHub repository."""

    def __init__(self, settings: Settings):
        self.token: str = settings.git_clone_token
        self.github_repo: str = self._normalize_repo(settings.effective_github_repo)
        self.branch: str = settings.backend_branch
        self.local_path: Optional[Path] = Path(settings.github_repo_path)

    @staticmethod
    def _normalize_repo(repo: str) -> str:
        repo = repo.rstrip("/")
        if repo.startswith("https://github.com/"):
            repo = repo[len("https://github.com/"):]
        if repo.endswith(".git"):
            repo = repo[:-4]
        return repo

    @staticmethod
    def _prepare_directory(target: Path) -> None:
        """Ensure target is an empty directory, creating or wiping it as needed."""
        if target.exists():
            if any(target.iterdir()):
                logger.info("Removing existing repo at %s.", target)
                shutil.rmtree(target, onerror=lambda f, p, _: (os.chmod(p, stat.S_IWRITE), f(p)))
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.mkdir(parents=True)

    def _git_clone(self, target: Path) -> None:
        """Run git clone into an already-prepared empty directory."""
        url = f"https://{self.token}@github.com/{self.github_repo}"
        logger.info("Cloning %s@%s → %s", self.github_repo, self.branch, target)
        subprocess.run(
            ["git", "clone", "--branch", self.branch, "--depth", "1", url, str(target)],
            check=True,
        )

    def clone(self, dest: Optional[str] = None) -> Path:
        target = Path(dest) if dest else self.local_path
        if target is None:
            raise ValueError("No destination path provided and github_repo_path is not set.")
        self._prepare_directory(target)
        self._git_clone(target)
        self.local_path = target
        return target

    def pull(self) -> Path:
        if self.local_path is None or not self.local_path.exists():
            raise ValueError("No local repo found. Call clone() first.")

        logger.info("Pulling %s in %s", self.branch, self.local_path)
        subprocess.run(
            ["git", "pull", "origin", self.branch],
            cwd=self.local_path,
            check=True,
        )
        return self.local_path

    def list_files(self) -> list[str]:
        if self.local_path is None or not self.local_path.exists():
            raise ValueError("No local repo found. Call clone() first.")

        result = subprocess.run(
            ["git", "ls-files"],
            cwd=self.local_path,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.splitlines()