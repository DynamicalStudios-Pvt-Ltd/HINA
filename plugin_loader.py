"""Dynamic Plugin / Custom Tool SDK loader for HINA.

Drop any `.py` file into the `plugins/` folder with a module docstring (or `TOOL_DESCRIPTION`)
and a `run(args: dict) -> str` function (or `TOOLS = {name: (desc, fn)}`) to expose custom tools.
"""
import importlib.util
import os
import shutil
import traceback
from dataclasses import dataclass
from typing import Callable


@dataclass
class LoadedPluginTool:
    name: str
    description: str
    fn: Callable[[dict], str]
    source_file: str


def ensure_default_plugins(plugins_dir: str, bundled_plugins_dir: str = ""):
    os.makedirs(plugins_dir, exist_ok=True)
    if bundled_plugins_dir and os.path.isdir(bundled_plugins_dir):
        if os.path.abspath(plugins_dir) == os.path.abspath(bundled_plugins_dir):
            return
        for fname in os.listdir(bundled_plugins_dir):
            if fname.endswith(".py") and not fname.startswith("_"):
                dst = os.path.join(plugins_dir, fname)
                src = os.path.join(bundled_plugins_dir, fname)
                if os.path.isfile(src) and not os.path.exists(dst):
                    try:
                        shutil.copy2(src, dst)
                    except OSError:
                        pass


def discover_plugins(plugins_dir: str) -> tuple[dict[str, LoadedPluginTool], list[dict]]:
    tools: dict[str, LoadedPluginTool] = {}
    errors: list[dict] = []
    if not plugins_dir or not os.path.isdir(plugins_dir):
        return tools, errors

    for fname in sorted(os.listdir(plugins_dir)):
        if not fname.endswith(".py") or fname.startswith("_"):
            continue
        fpath = os.path.join(plugins_dir, fname)
        if not os.path.isfile(fpath):
            continue
        stem = os.path.splitext(fname)[0]
        try:
            spec = importlib.util.spec_from_file_location(f"hina_plugin_{stem}", fpath)
            if not spec or not spec.loader:
                continue
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)

            mod_tools = getattr(mod, "TOOLS", None)
            if isinstance(mod_tools, dict):
                for tname, val in mod_tools.items():
                    if isinstance(val, (tuple, list)) and len(val) >= 2 and callable(val[1]):
                        tools[str(tname)] = LoadedPluginTool(
                            name=str(tname),
                            description=str(val[0]).strip(),
                            fn=val[1],
                            source_file=fname,
                        )
            elif callable(getattr(mod, "run", None)):
                tname = str(getattr(mod, "TOOL_NAME", stem)).strip() or stem
                desc = str(getattr(mod, "TOOL_DESCRIPTION", "") or (mod.__doc__ or f"Plugin tool {tname}")).strip()
                first_line = desc.splitlines()[0].strip() if desc else f"Plugin tool {tname}"
                tools[tname] = LoadedPluginTool(
                    name=tname,
                    description=first_line,
                    fn=mod.run,
                    source_file=fname,
                )
        except Exception as exc:
            errors.append({"file": fname, "error": f"{exc.__class__.__name__}: {exc}", "trace": traceback.format_exc()[-400:]})
    return tools, errors


def list_plugins_info(plugins_dir: str) -> dict:
    tools, errors = discover_plugins(plugins_dir)
    return {
        "plugins_dir": plugins_dir,
        "tools": [
            {"name": t.name, "description": t.description, "file": t.source_file}
            for t in tools.values()
        ],
        "errors": errors,
    }


def get_plugin_prompt_section(plugins_dir: str) -> str:
    tools, _ = discover_plugins(plugins_dir)
    if not tools:
        return ""
    lines = [f"- `{t.name}`: {t.description}" for t in tools.values()]
    return "Custom Plugins Loaded:\n" + "\n".join(lines[:20])


def run_plugin_tool(plugins_dir: str, tool_name: str, args: dict) -> str | None:
    tools, _ = discover_plugins(plugins_dir)
    entry = tools.get(tool_name)
    if not entry:
        return None
    try:
        res = entry.fn(args or {})
        text = res if isinstance(res, str) else repr(res)
        return text[:4500]
    except Exception as exc:
        return f"Plugin '{tool_name}' error: {exc}"
