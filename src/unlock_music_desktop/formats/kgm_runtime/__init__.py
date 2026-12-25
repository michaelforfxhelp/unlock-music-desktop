import asyncio
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Optional


class KgmRuntimeError(RuntimeError):
    pass


class KgmRuntime:
    def __init__(self, project_root: Optional[Path] = None) -> None:
        if project_root is None:
            if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                project_root = Path(sys._MEIPASS)
            else:
                project_root = Path(__file__).resolve().parents[4]
        if getattr(sys, "frozen", False):
            self.worker = project_root / "unlock_music_desktop" / "formats" / "kgm_runtime" / "worker.cjs"
            self.bundle = project_root / "vendor" / "kgm" / "KgmWasmBundle.js"
        else:
            self.worker = project_root / "src" / "unlock_music_desktop" / "formats" / "kgm_runtime" / "worker.cjs"
            self.bundle = project_root / "vendor" / "kgm" / "KgmWasmBundle.js"

    async def decode(self, source: Path, ext: str, output: Path) -> dict:
        if shutil.which("node") is None:
            raise KgmRuntimeError("Node.js is required to load the licensed KGM WASM component")
        if not self.worker.exists() or not self.bundle.exists():
            raise KgmRuntimeError("KGM WASM runtime is missing")

        output.parent.mkdir(parents=True, exist_ok=True)
        request = json.dumps({"command": "decode", "source": str(source), "ext": ext, "output": str(output)})

        env = dict(__import__("os").environ)
        env["KGM_BUNDLE"] = str(self.bundle)
        process = await asyncio.create_subprocess_exec(
            "node",
            str(self.worker),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )

        stdout, stderr = await asyncio.wait_for(process.communicate(request.encode("utf-8")), timeout=120)
        if process.returncode != 0:
            raise KgmRuntimeError(stderr.decode("utf-8", errors="replace").strip() or "Node.js KGM worker failed")

        try:
            result = json.loads(stdout.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise KgmRuntimeError("Invalid KGM worker response") from exc
        if not result.get("success"):
            raise KgmRuntimeError(result.get("error") or "KGM decoding failed")
        return result


__all__ = ["KgmRuntime", "KgmRuntimeError"]
