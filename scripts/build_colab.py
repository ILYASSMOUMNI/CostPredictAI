"""Assemble the standalone French Colab notebook from the versioned pipeline sources."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
cells=[]
def cell(kind,source):
    content={"id":f"cp-{len(cells):02}","cell_type":kind,"metadata":{},"source":source.strip().splitlines(True)}
    if kind=="code":
        content.update(execution_count=None,outputs=[])
    cells.append(content)
def md(s):cell("markdown",s)
def code(s):cell("code",s)
md("""# CostPredict AI · Prévoir les indices de production au Maroc
Dans Google Colab, choisir un environnement **CPU** puis **Exécution → Tout exécuter**. Ce notebook contient le code du pipeline. Il crée un dossier de travail distinct, vérifie les fichiers HCP, entraîne sept familles de modèles et enregistre les résultats dans un registre MLflow local à la session. H2O AutoML réalise une expérience supplémentaire sur les industries manufacturières. Le ZIP final permet de conserver les résultats après la fermeture de Colab.

La cible est un indice sectoriel en points, base 100 en 2018. Les quatre fichiers proviennent des [prix à la production](https://www.data.gov.ma/data/fr/dataset/data_i4167) et des [prix à la consommation](https://www.data.gov.ma/data/dataset/data_i4166) du HCP, sous ODbL.""")
code('''import os, sys, shutil, subprocess, tempfile, json, hashlib, importlib.util
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import urlopen
from zipfile import ZipFile, ZIP_DEFLATED
try:
    from IPython.display import display
except ImportError:
    display = print
import pandas as pd

RUN_H2O = True
COLAB = importlib.util.find_spec("google.colab") is not None if importlib.util.find_spec("google") else False
start_dir = Path.cwd()
work = Path(tempfile.mkdtemp(prefix="costpredict-", dir="/content" if COLAB else None))
print("Dossier de cette exécution", work)
def run(*args):
    subprocess.run([str(x) for x in args], cwd=work, env=env, check=True)
env = dict(os.environ, PYTHONUTF8="1", MLFLOW_TRACKING_URI="sqlite:///tracking.db",
           OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MLFLOW_ENABLE_SYSTEM_METRICS_LOGGING="false")''')
md("## 1. Code et environnement isolé\nLes versions de formation sont fixées. Le noyau Colab conserve ses propres dépendances. Une installation Python 3.11 existante peut être réutilisée hors Colab via COSTPREDICT_PYTHON.")
files=["requirements.lock","ml/ingestion/profile.py","ml/ingestion/storage.py","ml/preprocessing/features.py","ml/training/benchmark.py","ml/training/train_h2o.py","ml/training/sarima.py","ml/pipelines/prepare.py","workflows/orange/exchange.py","workflows/knime/prepare.py","data/reference/resources.json","data/reference/ckan-4167.json","data/reference/ckan-4166.json"]
source={p:(ROOT/p).read_text(encoding="utf8") for p in files}
code("source = "+repr(source)+'''
for name, text in source.items():
    target = work/name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf8")
print(len(source), "fichiers de code et de provenance extraits.")''')
code('''if os.environ.get("COSTPREDICT_PYTHON"):
    python = Path(os.environ["COSTPREDICT_PYTHON"]).resolve()
else:
    run(sys.executable, "-m", "pip", "install", "--quiet", "uv==0.10.8")
    run(sys.executable, "-m", "uv", "venv", "--python", "3.11", str(work/".venv"))
    python = work/".venv"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    run(sys.executable, "-m", "uv", "pip", "install", "--python", python, "-r", "requirements.lock")
run(python, "-c", "import sys, sklearn, mlflow; print(sys.version, sklearn.__version__, mlflow.__version__)")''')
md("""## 2. Ressources officielles et contrôle des octets
Le manifeste embarqué provient de CKAN. Le notebook demande les métadonnées courantes puis télécharge les quatre ressources du millésime documenté. Si le portail refuse les téléchargements ou a remplacé ses fichiers, Colab propose l’import des classeurs originaux. Il faut conserver leurs noms. Toute discordance d’empreinte arrête cette reproduction.""")
code('''manifest_path = work/"data/reference/resources.json"
manifest = json.loads(manifest_path.read_text(encoding="utf8"))
for package in ("4167", "4166"):
    try:
        url = "https://www.data.gov.ma/data/api/3/action/package_show?id=data_i"+package
        with urlopen(url, timeout=12) as response:
            current = json.load(response)["result"]
        print(package, current["license_title"], len(current["resources"]), "ressources au catalogue")
    except Exception as err:
        print("Métadonnées CKAN archivées utilisées pour", package, type(err).__name__)
def verified(item, data):
    return hashlib.sha256(data).hexdigest() == item["sha256"]
pending = []
for item in manifest:
    dst = work/"data/raw"/item["sha256"]/item["filename"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    supplied = Path(os.environ.get("COSTPREDICT_SOURCE_DIR", start_dir))/item["filename"]
    try:
        if supplied.is_file():
            data = supplied.read_bytes()
            mode = "copie locale vérifiée"
        else:
            with urlopen(item["url"], timeout=30) as resource:
                data = resource.read()
            mode = "téléchargement officiel"
        if not verified(item, data):
            raise ValueError("empreinte différente")
        dst.write_bytes(data)
        item["session_import"] = mode
    except Exception as err:
        pending.append(item)
        print(item["filename"], type(err).__name__)
if pending:
    if not COLAB:
        raise RuntimeError("Fournir les classeurs officiels dans COSTPREDICT_SOURCE_DIR puis relancer.")
    from google.colab import files
    print("Sélectionner les classeurs suivants :", [m["filename"] for m in pending])
    uploaded = {k.lower():v for k,v in files.upload().items()}
    for item in pending:
        data = uploaded[item["filename"]]
        if not verified(item, data):
            raise ValueError("Fichier différent du millésime officiel : "+item["filename"])
        (work/"data/raw"/item["sha256"]/item["filename"]).write_bytes(data)
        item["session_import"] = "import manuel vérifié"
for item in manifest:
    item["session_verified_utc"] = datetime.now(timezone.utc).isoformat()
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf8")
display(pd.DataFrame(manifest)[["filename","session_import","sha256","license"]])''')
md("## 3. Profil et faisabilité\nLe normaliseur vérifie les dimensions, la base, les nombres et les doublons contradictoires. Chaque jeu conserve sa propre unité et son propre grain.")
code('''run(python, "-m", "ml.pipelines.prepare")
profiles = [json.loads(p.read_text(encoding="utf8")) for p in (work/"data/processed").glob("*/*/profile.json")]
display(pd.DataFrame(profiles)[["dataset","base","months","usable","missing","duplicates","first","last"]])
ppi = next(p for p in profiles if p["dataset"]=="4167")
display(pd.DataFrame(ppi["sectors"]).T)
parquet = work/"data/processed/4167"/ppi["sha256"]/"indices.parquet"''')
md("## 4. Backtest et registre MLflow\nLes modèles sont ajustés sur des fenêtres croissantes. La MAE de validation détermine le gagnant de chaque paire secteur/horizon. Le test final sert à estimer l’erreur et la couverture. L’IPC reste disponible pour l’analyse économique. Les dates de première publication seraient nécessaires pour l’intégrer rigoureusement en prévision.")
code('''run(python, "-m", "ml.training.benchmark", parquet)
partitions = work/"data/processed/partitions"
reports = [json.loads(p.read_text(encoding="utf8")) for p in sorted(partitions.glob("*/*/benchmark.json"))]
rows = [{"secteur":r["sector"],"mois":r["horizon"],"gagnant":r["winner"],"MAE validation":r["validation"][r["winner"]]["mae"],
         "MAE test":r["test"]["mae"],"RMSE test":r["test"]["rmse"],"couverture test":r["test_coverage"]} for r in reports]
display(pd.DataFrame(rows))''')
md("## 5. H2O AutoML et échanges académiques\nH2O utilise son propre processus Java, une fenêtre de validation explicite et une fenêtre de classement. La validation comporte 12 observations. Les fichiers d’échange permettent de reproduire cette partition sur un poste équipé de KNIME ou Orange.")
code('''manufacturing = partitions/"488966dec428"/"1"
if RUN_H2O:
    if not shutil.which("java") and COLAB:
        run("apt-get","update","-qq")
        run("apt-get","install","-y","-qq","openjdk-17-jre-headless")
    run(python,"-m","ml.training.train_h2o",manufacturing,"--seconds","90")
    display(pd.read_csv(manufacturing/"h2o-leaderboard.csv"))
run(python,"-m","workflows.orange.exchange",manufacturing,"exports/orange")
source_file = next(m for m in manifest if m["filename"]=="i_i4167_data.xlsx")
run(python,"-m","workflows.knime.prepare","prepare",work/"data/raw"/source_file["sha256"]/source_file["filename"],"exports/knime")''')
md("## 6. Inférence sur une version enregistrée\nCette cellule charge le Challenger validé sur le registre local de cette exécution et calcule une prévision. Les alias de production de la plateforme restent sous le contrôle des opérateurs.")
infer='''import json, pandas as pd, mlflow
from mlflow import MlflowClient
from ml.preprocessing.features import features,slug
from pathlib import Path
r=json.loads(Path("data/processed/partitions/488966dec428/6/benchmark.json").read_text(encoding="utf8"))
name="ipp-"+slug(r["sector"])+"-h6"
v=MlflowClient().get_model_version_by_alias(name,"Challenger")
assert v.tags["validated"]=="true"
d=pd.read_parquet(Path("data/processed/4167")/r["dataset_version"]/"indices.parquet")
s=d[d.sector==r["sector"]].set_index("month").value.sort_index()
x=features(s,6).tail(1)
model=mlflow.pyfunc.load_model(f"models:/{name}/{v.version}")
value=float(model.predict(x)[0])
radius=float(v.tags["radius"])
print(dict(mois=str((x.index[-1]+pd.DateOffset(months=6)).date()),indice=value,borne_basse=value-radius,borne_haute=value+radius,version=v.version))'''
code("run(python, '-c', "+repr(infer)+")")
md("## 7. Télécharger les résultats\nL’archive contient les rapports, les fichiers d’échange, les données vérifiées, la base de suivi MLflow et les artefacts. Les URI de fichiers locales du registre se rapportent au dossier d’exécution. Pour recréer un registre sur une autre machine, relancer les cellules d’entraînement.")
code('''archive=work.parent/(work.name+"-resultats.zip")
with ZipFile(archive,"w",compression=ZIP_DEFLATED) as out:
    for folder in ("data","mlruns","mlartifacts","exports","ml","workflows"):
        for path in (work/folder).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                out.write(path,path.relative_to(work))
    for name in ("tracking.db","requirements.lock"):
        out.write(work/name,name)
print(archive, archive.stat().st_size, "octets")
if COLAB:
    from google.colab import files
    files.download(str(archive))''')
(ROOT/"notebooks/CostPredict_AI_Colab.ipynb").write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"colab":{"name":"CostPredict_AI_Colab.ipynb"}},cells=cells),ensure_ascii=False,indent=1),encoding="utf8")

