from unlock_music_desktop.formats.catalog import FORMAT_SPECS


def protected_format_status() -> list[dict[str, str]]:
    """Return a user-facing capability summary without exposing or loading proprietary runtimes."""
    protected_handlers = {"mg3d", "ncm", "ncm_cache", "xm", "kwm", "qmc", "qmc_cache", "tm", "kgm", "joox", "ximalaya"}
    return [
        {
            "format": spec.name,
            "extensions": ", ".join(spec.extensions),
            "status": "未接入授权组件",
            "detail": spec.notes,
        }
        for spec in FORMAT_SPECS
        if spec.handler in protected_handlers
    ]
