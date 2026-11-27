"""
Scarica LibreHardwareMonitorLib (la libreria che legge i sensori del PC)
e tutte le librerie di cui ha bisogno, prendendole da NuGet (il "negozio"
ufficiale delle librerie .NET). I file .dll finiscono nella cartella "librerie".

Si usa una sola volta (lo fa da solo installa.bat).
"""
import io
import shutil
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

PACCHETTO = "LibreHardwareMonitorLib"
VERSIONE = "0.9.6"

# Preferenze per .NET Framework 4.7.2 (quello già presente in Windows 11),
# dalla più adatta alla meno adatta.
FRAMEWORK = ["net472", "net471", "net47", "net462", "net461", "net46",
             "net452", "net451", "net45", "netstandard2.0",
             "netstandard1.6", "netstandard1.3", "netstandard1.1", "netstandard1.0"]
GRUPPI = {".netframework4.7.2": "net472", "net472": "net472",
          ".netframework4.6.2": "net462", "net462": "net462",
          ".netframework4.6.1": "net461", "net461": "net461",
          ".netframework4.5": "net45", "net45": "net45",
          ".netstandard2.0": "netstandard2.0", "netstandard2.0": "netstandard2.0"}

CARTELLA = Path(__file__).resolve().parent.parent / "librerie"
URL = "https://api.nuget.org/v3-flatcontainer/{id}/{ver}/{id}.{ver}.nupkg"


def scarica(pid, ver):
    url = URL.format(id=pid.lower(), ver=ver.lower())
    with urllib.request.urlopen(url, timeout=60) as r:
        return zipfile.ZipFile(io.BytesIO(r.read()))


def dipendenze(zf):
    nome = next(n for n in zf.namelist() if n.endswith(".nuspec"))
    radice = ET.fromstring(zf.read(nome))
    ns = radice.tag.split("}")[0] + "}" if radice.tag.startswith("{") else ""
    gruppi = {}
    for g in radice.iter(ns + "group"):
        tfm = GRUPPI.get((g.get("targetFramework") or "").lower())
        if tfm:
            gruppi[tfm] = [(d.get("id"), d.get("version").strip("[]()").split(",")[0])
                           for d in g.iter(ns + "dependency")]
    for tfm in FRAMEWORK:
        if tfm in gruppi:
            return gruppi[tfm]
    return []


def cartella_migliore(zf, prefisso):
    presenti = {n.split("/")[len(prefisso.split("/")) - 1].lower()
                for n in zf.namelist() if n.lower().startswith(prefisso.lower())
                and n.lower().endswith(".dll")}
    for tfm in FRAMEWORK:
        if tfm in presenti:
            return tfm
    return None


def estrai(zf, pid):
    copiati = []
    # Prima la versione specifica per Windows 64 bit, poi quella generica
    for prefisso in ("runtimes/win-x64/lib/", "lib/"):
        tfm = cartella_migliore(zf, prefisso)
        if not tfm:
            continue
        for n in zf.namelist():
            if n.lower().startswith(f"{prefisso}{tfm}/".lower()) and n.lower().endswith(".dll"):
                dest = CARTELLA / Path(n).name
                with zf.open(n) as s, open(dest, "wb") as d:
                    shutil.copyfileobj(s, d)
                copiati.append(dest.name)
        break
    # Eventuali librerie native (non .NET) per Windows 64 bit
    for n in zf.namelist():
        if n.lower().startswith("runtimes/win-x64/native/") and n.lower().endswith(".dll"):
            dest = CARTELLA / Path(n).name
            with zf.open(n) as s, open(dest, "wb") as d:
                shutil.copyfileobj(s, d)
            copiati.append(dest.name)
    return copiati


def main():
    CARTELLA.mkdir(exist_ok=True)
    da_fare = [(PACCHETTO, VERSIONE)]
    fatti = set()
    while da_fare:
        pid, ver = da_fare.pop()
        if pid.lower() in fatti:
            continue
        fatti.add(pid.lower())
        print(f"  Scarico {pid} {ver} ...")
        zf = scarica(pid, ver)
        file = estrai(zf, pid)
        if file:
            print("     ->", ", ".join(file))
        da_fare.extend(dipendenze(zf))
    print(f"\nFatto. Librerie salvate in: {CARTELLA}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("ERRORE durante il download delle librerie:", e)
        sys.exit(1)
