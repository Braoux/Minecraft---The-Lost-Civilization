"""Check pinned third-party Core artifacts as inert bytes, without installing Minecraft."""
import hashlib
import io
import json
from pathlib import Path
import re
import tomllib
import urllib.parse
import urllib.request
import zipfile

from build import build

MAVEN = "https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/"
INSTALLER = MAVEN + "neoforge-21.1.268-installer.jar"
INSTALLER_SHA = "6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff"
MOD_URL = re.compile(r"https://cdn\.modrinth\.com/data/[A-Za-z0-9]{8}/versions/[A-Za-z0-9]{8}/[A-Za-z0-9._+\-]+\.jar")
INSTALLER_LIMIT = 12 * 1024**2
METADATA_LIMIT = 1024**2
NESTED_JAR_LIMIT = 48 * 1024**2
EXPECTED = {
    "create": ({"create", "flywheel", "ponder"}, "[21.1.219,)"),
    "sable": ({"sable", "sablecompanion", "veil"}, "[21.1.228,)"),
    "aeronautics_bundled": ({"aeronautics_bundled", "aeronautics", "offroad", "simulated"}, "[21.1.247,)"),
}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f"Redirect refused ({code}): {req.host}")


def download(url, limit):
    assert url in {INSTALLER, INSTALLER + ".sha256"} or MOD_URL.fullmatch(url), "Unapproved artifact URL"
    opener = urllib.request.build_opener(NoRedirect())
    req = urllib.request.Request(url, headers={"User-Agent": "The-Lost-Civilization-CI/0.1"})
    with opener.open(req, timeout=30) as reply:
        data = reply.read(limit + 1)
    assert len(data) <= limit, "Artifact exceeds the size limit"
    return data


def pick(archive, name, limit=METADATA_LIMIT):
    assert archive.getinfo(name).file_size <= limit, f"ZIP member too large: {name}"
    return archive.read(name)


def metadata(archive):
    path = "META-INF/neoforge.mods.toml"
    if path not in archive.namelist():
        return {}
    return tomllib.loads(pick(archive, path).decode("utf-8"))


def inspect_mod(entry):
    url, = entry["downloads"]
    data = download(url, entry["fileSize"])
    assert len(data) == entry["fileSize"]
    for algo in ("sha512", "sha1"):
        assert hashlib.new(algo, data).hexdigest() == entry["hashes"][algo], f"{algo}: {entry['path']}"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest = metadata(archive)
        mod_id, = [m["modId"] for m in manifest["mods"]]
        found = {mod_id}
        required = {dep["modId"]: dep["versionRange"] for dep in manifest["dependencies"][mod_id]
                    if dep["type"] == "required"}
        nested = json.loads(pick(archive, "META-INF/jarjar/metadata.json"))
        for jar in nested["jars"]:
            name = jar["path"]
            assert name.startswith("META-INF/jarjar/") and name.endswith(".jar")
            with zipfile.ZipFile(io.BytesIO(pick(archive, name, NESTED_JAR_LIMIT))) as inner:
                found.update(x["modId"] for x in metadata(inner).get("mods", []))
    expected, minimum = EXPECTED[mod_id]
    assert expected <= found, (expected, found)
    assert required["neoforge"] == minimum and required["minecraft"] == "[1.21.1]"
    print(f"{mod_id}: file size and both published hashes match; top-level and embedded metadata inspected.")
    return mod_id


def main():
    directory = Path(__file__).parent
    spec = json.loads((directory / "core.index.json").read_text(encoding="utf-8"))
    with zipfile.ZipFile(io.BytesIO(build(spec, "core"))) as core:
        index = json.loads(core.read("modrinth.index.json"))
    assert index["dependencies"] == {"minecraft": "1.21.1", "neoforge": "21.1.268"}
    assert {inspect_mod(entry) for entry in index["files"]} == set(EXPECTED)
    recorded = download(INSTALLER + ".sha256", 1024).decode("ascii").strip().split()[0]
    installer = download(INSTALLER, INSTALLER_LIMIT)
    assert hashlib.sha256(installer).hexdigest() == recorded == INSTALLER_SHA
    with zipfile.ZipFile(io.BytesIO(installer)) as archive:
        profile = json.loads(pick(archive, "install_profile.json"))
        assert profile["minecraft"] == "1.21.1" and profile["version"] == "neoforge-21.1.268"
    print("NeoForge installer package matches SHA-256 and declares the right Minecraft version; NOT executed.")
    print("No Minecraft game files downloaded, no EULA acceptance and no server launch.")


if __name__ == "__main__":
    main()
