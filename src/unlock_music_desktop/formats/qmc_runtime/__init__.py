import asyncio
import json
import shutil
import os
import sys
from pathlib import Path
from typing import Optional


class QmcRuntimeError(RuntimeError):
    pass


class QmcRuntime:
    def __init__(self, project_root: Optional[Path] = None) -> None:
        if project_root is None:
            if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
                project_root = Path(sys._MEIPASS)
            else:
                project_root = Path(__file__).resolve().parents[4]
        if getattr(sys, "frozen", False):
            self.worker = project_root / "unlock_music_desktop" / "formats" / "qmc_runtime" / "worker.cjs"
            self.bundle = project_root / "vendor" / "qmc" / "QmcWasmBundle.js"
        else:
            self.worker = project_root / "src" / "unlock_music_desktop" / "formats" / "qmc_runtime" / "worker.cjs"
            self.bundle = project_root / "vendor" / "qmc" / "QmcWasmBundle.js"

    async def decode(self, source: Path, ext: str, output: Path) -> dict:
        if shutil.which("node") is None:
            raise QmcRuntimeError("Node.js is required to load the licensed QMC WASM component")
        if not self.worker.exists() or not self.bundle.exists():
            raise QmcRuntimeError("QMC WASM runtime is missing")

        output.parent.mkdir(parents=True, exist_ok=True)
        request = json.dumps({"command": "decode", "source": str(source), "ext": ext, "output": str(output)})
        env = dict(os.environ)
        env["QMC_BUNDLE"] = str(self.bundle)
        process = await asyncio.create_subprocess_exec(
            "node", str(self.worker),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
        )
        stdout, stderr = await asyncio.wait_for(process.communicate(request.encode("utf-8")), timeout=120)
        if process.returncode != 0:
            raise QmcRuntimeError(stderr.decode("utf-8", "replace").strip() or "Node.js QMC worker failed")
        try:
            result = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise QmcRuntimeError("Invalid QMC worker response") from exc
        if not result.get("success"):
            raise QmcRuntimeError(result.get("error") or "QMC decoding failed")
        return result
