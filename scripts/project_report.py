"""Build the French project report from versioned CostPredict evidence."""
from pathlib import Path
import csv
import json
from xml.sax.saxutils import escape

from openpyxl import load_workbook
from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output/pdf/CostPredict_AI_Rapport_de_projet.pdf"
NAVY = colors.HexColor("#10273F")
GREEN = colors.HexColor("#00765B")
INK = colors.HexColor("#24384B")
MUTED = colors.HexColor("#506474")
PALE = colors.HexColor("#EAF5F0")
LINE = colors.HexColor("#CFDBE3")
WHITE = colors.white

def prepare_fonts():
    for directory, regular, bold in [
        (Path("C:/Windows/Fonts"), "calibri.ttf", "calibrib.ttf"),
        (Path("/usr/share/fonts/truetype/dejavu"), "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
    ]:
        if (directory / regular).is_file():
            pdfmetrics.registerFont(TTFont("Report", str(directory / regular)))
            pdfmetrics.registerFont(TTFont("Report-Bold", str(directory / bold)))
            pdfmetrics.registerFontFamily("Report", normal="Report", bold="Report-Bold")
            return
    raise FileNotFoundError("Installer Calibri ou DejaVu Sans.")

def load_json(path):
    return json.loads(path.read_text(encoding="utf8"))

def decimal(value, places=2):
    return f"{value:,.{places}f}".replace(",", " ").replace(".", ",")

def render_report():
    prepare_fonts()
    manifest = load_json(ROOT / "data/reference/resources.json")
    workbook_digests = {row["dataset"]: row["sha256"] for row in manifest
                        if row["filename"].endswith("_data.xlsx")}
    profiles = {
        code: load_json(ROOT / "data/processed" / code / workbook_digests[code] / "profile.json")
        for code in ("4167", "4166")
    }
    results = ROOT / "data/processed/partitions/488966dec428"
    report = load_json(results / "6/benchmark.json")
    forecast = load_json(ROOT / "docs/compose-verification.json")["forecast"]
    with (results / "1/h2o-leaderboard.csv").open(encoding="utf8") as file:
        leaderboard = sorted(csv.DictReader(file), key=lambda row: float(row["mae"]))
    official = ROOT / "data/raw" / profiles["4167"]["sha256"] / "i_i4167_data.xlsx"
    with official.open("rb") as handle:
        workbook = load_workbook(handle, read_only=True, data_only=True)
        ipp = list(workbook["Data"].values)
        workbook.close()
    position = ipp[1].index("Juill-2026")
    origin_index = next(row[position] for row in ipp[2:] if "Manufacturi" in row[0])
    style = {
        "body": ParagraphStyle("body", fontName="Report", fontSize=12, leading=17,
                               textColor=INK, spaceAfter=10, alignment=TA_LEFT),
        "small": ParagraphStyle("small", fontName="Report", fontSize=10, leading=13.5,
                                textColor=MUTED, spaceAfter=6),
        "title": ParagraphStyle("title", fontName="Report-Bold", fontSize=34, leading=36,
                                textColor=NAVY, spaceAfter=16),
        "section": ParagraphStyle("section", fontName="Report-Bold", fontSize=26, leading=29,
                                  textColor=NAVY, spaceAfter=14),
        "sub": ParagraphStyle("sub", fontName="Report-Bold", fontSize=14, leading=17,
                              textColor=NAVY, spaceBefore=9, spaceAfter=5),
        "eyebrow": ParagraphStyle("eyebrow", fontName="Report-Bold", fontSize=11, leading=15,
                                  textColor=GREEN, spaceAfter=7),
        "white": ParagraphStyle("white", fontName="Report-Bold", fontSize=10, leading=13,
                                textColor=WHITE),
        "cell": ParagraphStyle("cell", fontName="Report", fontSize=10.5, leading=14, textColor=INK),
    }
    sections = []
    def p(content, kind="body"):
        sections.append(Paragraph(content, style[kind]))

    def page(number, heading):
        sections.append(PageBreak())
        p(number, "eyebrow")
        p(heading, "section")

    def table(headers, rows, widths):
        content = [[Paragraph(escape(str(x)), style["white"]) for x in headers]]
        content.extend([Paragraph(escape(str(x)).replace("\n", "<br/>"), style["cell"])
                        for x in row] for row in rows)
        box = Table(content, colWidths=widths, hAlign="LEFT", repeatRows=1)
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE]),
            ("LINEBELOW", (0, 0), (-1, -1), .35, LINE),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        sections.extend([box, Spacer(1, 10)])

    def reference(title, url):
        p(f'<link href="{escape(url)}" color="#00765B">{escape(title)}</link>', "small")

    p("RAPPORT DE PROJET", "eyebrow")
    p("CostPredict AI", "title")
    p("Prévision des indices de prix à la production et analyse du risque d’achat au Maroc")
    p("Projet académique MLOps • 25 novembre 2026", "small")
    sections.append(Spacer(1, 26))
    table(["364", "12", "4"],
          [["observations IPP", "couples secteur et horizon évalués", "outils académiques intégrés"]],
          [169, 169, 169])
    p("Résumé", "sub")
    p("CostPredict AI transforme des indices publics du Haut-Commissariat au Plan (HCP) en prévisions traçables et en scénarios budgétaires. L’application web et le client Android consomment une API commune. Le pipeline impose une séparation temporelle, compare chaque modèle à la persistance et enregistre les versions dans MLflow avant leur déploiement.")
    p("Le gradient boosting est retenu à six mois pour la fabrication hors cokéfaction et raffinage. La persistance est retenue pour les onze autres couples. Le stress test exploite la prévision et ses bornes afin d’estimer combien provisionner pour la part exposée des achats.")
    p("Contenu du rapport", "sub")
    for title in ["p. 02  Données et objectif", "p. 03  Architecture et outils académiques",
                  "p. 04  Protocole de prévision", "p. 05  Résultats expérimentaux",
                  "p. 06  Cas d’usage et stress test", "p. 07  Exploitation, limites et soutenance"]:
        p(title, "small")

    page("01 / DONNÉES", "Les données de prix du HCP")
    p("La question métier est de quantifier l’effet possible d’une évolution sectorielle sur un budget. La cible du modèle est l’indice mensuel des prix à la production (IPP). Une entreprise définit la part du budget exposée à la série ainsi que sa propre hypothèse de volume.")
    table(["Indicateur HCP", "Période et base", "Contrôles à l’import"], [
        ["IPP • CKAN data_i4167", "Janv. 2019 à juil. 2026\nBase 100 en 2018",
         f'{profiles["4167"]["usable"]:,} observations\n4 secteurs × 91 mois'.replace(",", " ")],
        ["IPC • CKAN data_i4166", "Janv. 2017 à août 2026\nBase 100 en 2017",
         f'{profiles["4166"]["usable"]:,} observations\n2 744 séries × 116 mois'.replace(",", " ")],
    ], [160, 160, 187])
    p("Les quatre ressources XLSX, données et métadonnées, ont été récupérées par CKAN. Leurs empreintes SHA-256 concordent avec les fichiers remis au projet. Les deux jeux sont distribués sous licence ODbL et comptent zéro valeur manquante et zéro doublon après vérification des clés.")
    p("Grain et contrôles", "sub")
    p("L’IPP est identifié par secteur et mois. L’IPC conserve le territoire, le groupe de produits et le mois. L’ingestion vérifie les en-têtes, la base et les nombres, puis transforme les mois en lignes et écrit un Parquet par empreinte. Les valeurs contradictoires sur une même clé arrêtent l’import.")
    p("L’IPC reste consultable comme indicateur de contexte. Son utilisation comme variable prédictive exigerait un historique des dates de publication par observation. Deux séries IPP, eau et électricité, sont constantes sur l’extrait étudié.")
    p("Sources officielles", "sub")
    reference("HCP • Indice des prix à la production (mensuel, base 2018)", "https://www.data.gov.ma/data/fr/dataset/data_i4167")
    reference("HCP • Indice des prix à la consommation (mensuel, base 2017)", "https://www.data.gov.ma/data/dataset/data_i4166")

    page("02 / ARCHITECTURE", "De CKAN au modèle servi")
    p("Docker Compose orchestre le web Next.js, FastAPI, PostgreSQL, MLflow et un worker Python. Flutter accède à la même API. Les secrets sont lus depuis l’environnement et les volumes conservent la base et les artefacts.")
    diagram = Drawing(507, 161)
    boxes = [("Portail HCP", "XLSX + manifeste"), ("Worker ML", "Contrôles + backtest"),
             ("MLflow", "Versions + alias"), ("FastAPI", "Inférence + calculs")]
    for idx, (name, detail) in enumerate(boxes):
        x = idx * 130
        diagram.add(Rect(x, 88, 117, 50, rx=6, ry=6, fillColor=PALE, strokeColor=LINE))
        diagram.add(String(x+8, 116, name, fontName="Report-Bold",fontSize=12,fillColor=NAVY))
        diagram.add(String(x+8, 100, detail,fontName="Report",fontSize=9,fillColor=INK))
        if idx < 3:
            diagram.add(Line(x+117,113,x+130,113,strokeColor=GREEN))
    diagram.add(Line(448,88,448,58,strokeColor=GREEN))
    diagram.add(Rect(287,18,220,40,rx=6,ry=6,fillColor=NAVY,strokeColor=NAVY))
    diagram.add(String(300,34,"Next.js et Flutter • utilisateurs",fontName="Report-Bold",fontSize=12,fillColor=WHITE))
    sections.append(diagram)
    p("Rôle des quatre outils", "sub")
    table(["Outil", "Contribution au projet et preuve"], [
        ["KNIME", "Reconstruction de la préparation et des partitions. L’équivalent Python concorde sur 54 lignes d’apprentissage et 12 de validation pour la fabrication à un mois. Le guide décrit le lancement natif."],
        ["Orange Data Mining", "Canevas natif exécuté avec 13 widgets. Régression linéaire, forêt et arbre sont comparés sur les mêmes 12 mois de validation. Les prévisions exportées sont journalisées."],
        ["H2O AutoML", f"{len(leaderboard)} modèles au classement pour la fabrication à un mois. L’apprentissage, la validation et le classement utilisent des fenêtres explicites, avec nfolds=0."],
        ["MLflow", "Suivi des métriques, signatures, jeux de données et artefacts. Les alias Challenger et Champion pilotent la promotion et la restauration."],
    ],[133,374])

    page("03 / MÉTHODE", "Évaluer sans fuite temporelle")
    p("Le pipeline entraîne un modèle direct par couple secteur et horizon, à un, trois ou six mois. À chaque origine, il observe l’IPP publié à cette date, puis construit les retards, moyennes mobiles, variations et variables saisonnières. La cible correspond au mois d’origine décalé de l’horizon.")
    p("Le benchmark applique des fenêtres d’apprentissage croissantes. Chaque réajustement utilise les cibles déjà observables à l’origine. Les transformations des modèles sont ajustées sur ces lignes. Les douze origines de validation servent à choisir le modèle. Les douze origines de test mesurent l’erreur après ce choix.")
    table(["Étape", "Fabrication, six mois", "Règle"], [
        ["Apprentissage", "Janv. 2020 à sept. 2023", "Les dates de fin désignent les cibles connues."],
        ["Validation", "Mars 2024 à févr. 2025", "Minimiser la MAE. La persistance est prioritaire en cas d’égalité."],
        ["Test", "Août 2025 à juil. 2026", "Mesurer la qualité hors sélection et la couverture empirique."],
    ],[118,153,236])
    p("Modèles et intervalles", "sub")
    p("La persistance et la persistance saisonnière servent de références. Le benchmark compare aussi les régressions linéaire et Ridge, Random Forest, Gradient Boosting et XGBoost. L’historique disponible reste en dessous du seuil d’apprentissage fixé pour SARIMA.")
    p("L’intervalle ajoute et retranche le quantile empirique à 90 % des erreurs absolues de validation. Le test indique combien de cibles tombent dans l’intervalle. La métrique principale est la MAE en points d’indice. Le rapport machine calcule aussi RMSE, MAPE, sMAPE, biais et latence.")

    page("04 / RÉSULTATS", "Le gain mesuré du boosting")
    p("La persistance est retenue pour 11 des 12 couples. Pour la fabrication à six mois, le gradient boosting obtient une MAE de validation de " +
      decimal(report["validation"]["boost"]["mae"]) + " point contre " +
      decimal(report["validation"]["naive"]["mae"]) + " pour la persistance.")
    p("MAE de validation • fabrication à six mois", "sub")
    labels = dict(naive="Persistance", seasonal="Pers. saisonnière", ridge="Ridge", linear="Rég. linéaire",
                  forest="Random Forest", boost="Gradient Boosting", xgb="XGBoost")
    chart = Drawing(507,190)
    for i,(key, metric) in enumerate(sorted(report["validation"].items(),key=lambda pair:pair[1]["mae"])):
        y=164-i*24
        width=metric["mae"]*64
        chart.add(String(0,y+1,labels[key],fontName="Report",fontSize=10.5,fillColor=INK))
        chart.add(Rect(115,y,width,12,fillColor=GREEN if key=="boost" else LINE,strokeColor=None))
        chart.add(String(122+width,y+1,decimal(metric["mae"]),fontName="Report-Bold",fontSize=10,fillColor=NAVY))
    sections.append(chart)
    table(["MAE test", "RMSE test", "Biais test", "Couverture"],
          [[decimal(report["test"]["mae"],3),decimal(report["test"]["rmse"],3),
            decimal(report["test"]["bias"],3),"12 / 12 observations"]], [123,123,113,148])
    p("La couverture de 12 observations sur 12 décrit ce test historique. La taille de l’échantillon et la dépendance entre mois limitent une généralisation à de futurs chocs.")
    p("Outils complémentaires", "sub")
    p(f'À un mois, H2O obtient une MAE de {decimal(float(leaderboard[0]["mae"]),4)} avec {escape(leaderboard[0]["model_id"].split("_")[0])}. Pour Orange, les MAE de validation sont de 0,4583 pour la régression linéaire, 0,1587 pour la forêt et 0,2765 pour l’arbre. La persistance Python obtient 0,1417 sur ces mois. Orange et H2O utilisent un ajustement fixe. Le benchmark Python réajuste à chaque origine.')

    page("05 / CAS D’USAGE", "Stress test du budget achats")
    p(f'Le modèle <b>{escape(forecast["model"])} v{forecast["model_version"]}</b> sert le cas manufacturier à six mois. L’origine est juillet 2026, avec un IPP de {decimal(origin_index,1)}. Le mois cible est janvier 2027.')
    p("Exemple de soutenance", "sub")
    p("L’entreprise saisit 100 000 MAD par mois, 60 % d’exposition et un volume stable. La référence à six mois atteint 600 000 MAD. Le stress test appelle le modèle Champion et calcule trois budgets, puis propose un CSV et une fiche imprimable.")
    budget = 600_000
    rows = []
    for label, key in [("Borne basse","lower"),("Prévision centrale","prediction"),("Borne haute","upper")]:
        ipp_value = forecast[key]
        variation = 100*(ipp_value/origin_index-1)
        total = round(budget*(1+.6*variation/100),2)
        rows.append((label, decimal(ipp_value), f"{decimal(variation)} %", decimal(total), decimal(total-budget)))
    table(["Cas", "IPP", "Variation", "Total MAD", "Écart MAD"], rows, [127,65,87,111,117])
    reserve = round(budget*(1+.6*(forecast["upper"]/origin_index-1)),2)-round(budget*(1+.6*(forecast["prediction"]/origin_index-1)),2)
    p(f'La borne haute requiert une réserve de <b>{decimal(reserve)} MAD</b> au-dessus du scénario central. La fiche reprend le secteur, les hypothèses, les dates, la version du modèle et l’empreinte du jeu d’inférence.')
    p("Hypothèse budgétaire", "sub")
    p("La variation relative de l’IPP est celle du mois cible par rapport à l’origine. Le calcul applique uniformément cette variation à la part exposée pendant l’horizon. Le volume modifie cette même part. L’IPP est un indicateur sectoriel. Le prix payé dépend du contrat, de la qualité et des conditions de livraison.")
    p("Les hypothèses de budget de cette page sont illustratives. Les valeurs d’indice et les bornes proviennent du modèle réellement servi.", "small")

    page("06 / EXPLOITATION", "Déployer, vérifier et présenter")
    p("Le worker contrôle les nouvelles ressources CKAN, versionne les données et crée les expériences. L’opérateur examine le Challenger avant promotion. Le serveur charge l’alias Champion et fournit le numéro exact du modèle dans chaque réponse. Le journal trace la première promotion et un test isolé vérifie la restauration.")
    p("Sécurité et contrôles", "sub")
    p("L’accès utilise des JWT et Argon2. L’organisation de l’utilisateur détermine l’accès aux prévisions enregistrées, budgets et alertes. Les données officielles sont communes. Le web sert les jetons par cookie HttpOnly et Flutter utilise le stockage sécurisé. Le worker rapproche une prévision d’une valeur réelle quand cette valeur devient disponible.")
    p("Parcours conseillé pour la soutenance", "sub")
    table(["Séquence", "Action à démontrer"], [
        ["1 • Données", "Ouvrir l’historique manufacturier et le manifeste. Identifier la base 2018, le dernier mois et l’empreinte."],
        ["2 • Modèle", "Dans MLflow, montrer la persistance, le boosting et l’alias Champion. Présenter la séparation chronologique."],
        ["3 • Décision", "Ouvrir Stress test budgétaire, garder six mois, calculer les trois budgets et exporter la fiche."],
        ["4 • Mobile", "Sur Android, ouvrir le même secteur, consulter l’historique et régler un seuil d’alerte."],
    ],[136,371])
    p("Limites du périmètre vérifié", "sub")
    p("Le Champion actif de la démonstration est celui de la fabrication à six mois. Les autres versions requièrent une promotion. Le workflow natif KNIME reste à exécuter. Le test prospectif exige des observations HCP postérieures à juillet 2026.")
    p("Pièces de preuve dans le dépôt", "sub")
    p("Manifeste CKAN et profils Parquet · Rapports benchmark.json et classement H2O · Canevas Orange et exports · docs/compose-verification.json · IMPLEMENTATION_STATUS.md", "small")

    def footer(canvas, doc):
        canvas.setFillColor(GREEN)
        canvas.rect(0, A4[1]-7, A4[0], 7, fill=1, stroke=0)
        canvas.setStrokeColor(LINE)
        canvas.line(44,47,A4[0]-44,47)
        canvas.setFillColor(MUTED)
        canvas.setFont("Report",9.5)
        canvas.drawString(44,31,"CostPredict AI  /  Rapport de projet")
        canvas.drawRightString(A4[0]-44,31,f"{doc.page:02d}  /  07")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=38, rightMargin=38,
                            topMargin=44, bottomMargin=63, title="CostPredict AI - Rapport de projet",
                            subject="Prévision IPP, MLOps et stress test achats")
    doc.build(sections,onFirstPage=footer,onLaterPages=footer)

if __name__ == "__main__":
    render_report()
