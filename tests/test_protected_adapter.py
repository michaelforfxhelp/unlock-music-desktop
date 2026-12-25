from unlock_music_desktop.formats.protected import ComponentStatus, LicensedComponent, LicensedProtectedDecoder


def test_unavailable_protected_component_is_rejected(tmp_path):
    import asyncio
    from pathlib import Path

    component = LicensedComponent("KGM", "未指定获授权组件", "未审核", False)
    decoder = LicensedProtectedDecoder("酷狗音乐", ("kgm", "kgma", "vpr"), component)

    async def exercise():
        from unlock_music_desktop.core.interfaces import DecodeConfig

        async def progress(event):
            return None

        try:
            await decoder.decode(Path("song.kgm"), DecodeConfig(output_dir=tmp_path), progress)
        except Exception as exc:
            assert "拒绝未经授权" in str(exc)
        else:
            raise AssertionError("unapproved protected components must be rejected")

    asyncio.run(exercise())


def test_available_component_still_requires_runtime_adapter(tmp_path):
    from pathlib import Path

    import asyncio

    component = LicensedComponent("QMC", "authorized-package", "BSD-3-Clause", True, ComponentStatus.AVAILABLE)
    decoder = LicensedProtectedDecoder("QQ 音乐", ("qmc0",), component)

    async def exercise():
        from unlock_music_desktop.core.interfaces import DecodeConfig

        async def progress(event):
            return None

        try:
            await decoder.decode(Path("song.qmc0"), DecodeConfig(output_dir=tmp_path), progress)
        except Exception as exc:
            assert "运行时适配尚未实现" in str(exc)
        else:
            raise AssertionError("runtime adapter must exist before decoding")

    asyncio.run(exercise())
