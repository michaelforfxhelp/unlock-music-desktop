from enum import Enum
from pathlib import Path


class ConflictPolicy(str, Enum):
    OVERWRITE = "overwrite"
    SKIP = "skip"
    RENAME = "rename"


class OutputPlan:
    def __init__(
        self,
        output_dir: Path,
        conflict_policy: ConflictPolicy = ConflictPolicy.RENAME,
        preserve_relative_dirs: bool = False,
        source_roots: tuple[Path, ...] = (),
    ) -> None:
        self.output_dir = output_dir.expanduser().resolve()
        self.conflict_policy = conflict_policy
        self.preserve_relative_dirs = preserve_relative_dirs
        self.source_roots = tuple(root.expanduser().resolve() for root in source_roots)

    def destination(self, source: Path, output_format: str) -> Path:
        source = source.expanduser().resolve()
        relative = source.stem + "." + output_format.lstrip(".")

        if self.preserve_relative_dirs:
            base = self._source_base(source)
            if base is not None:
                try:
                    relative = str(source.relative_to(base).with_suffix("." + output_format.lstrip(".")))
                except ValueError:
                    relative = source.stem + "." + output_format.lstrip(".")

        destination = self.output_dir / relative
        if self.conflict_policy == ConflictPolicy.RENAME:
            destination = self._available_name(destination)
        return destination

    def prepare_destination(self, source: Path, output_format: str) -> tuple[Path, bool]:
        destination = self.destination(source, output_format)
        if destination.exists():
            if self.conflict_policy == ConflictPolicy.SKIP:
                return destination, False
            if self.conflict_policy == ConflictPolicy.OVERWRITE:
                return destination, True
        return destination, True

    def _source_base(self, source: Path) -> Path | None:
        if not self.source_roots:
            return None
        candidates = [root for root in self.source_roots if root == source or root in source.parents]
        if not candidates:
            return None
        return max(candidates, key=lambda root: len(root.parts))

    @staticmethod
    def _available_name(destination: Path) -> Path:
        if not destination.exists():
            return destination

        index = 1
        while True:
            candidate = destination.with_name(f"{destination.stem} ({index}){destination.suffix}")
            if not candidate.exists():
                return candidate
            index += 1


async def write_atomic(destination: Path, data: bytes) -> Path:
    """Write to a sibling temporary file and atomically replace destination."""
    import asyncio

    destination = destination.resolve()
    await asyncio.to_thread(_write_atomic_sync, destination, data)
    return destination


def _write_atomic_sync(destination: Path, data: bytes) -> None:
    import os
    import tempfile

    destination.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=".unlock-music-", dir=destination.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
