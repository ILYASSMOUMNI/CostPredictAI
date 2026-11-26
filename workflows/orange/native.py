"""Build, reload and execute Orange Canvas using real chronological partitions."""

import csv
import importlib
import os
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from AnyQt.QtWidgets import QApplication
from orangecanvas.registry import WidgetRegistry, WidgetDescription
from orangecanvas.scheme import Scheme
from orangecanvas.scheme.readwrite import scheme_load, scheme_to_ows_stream
from orangewidget.workflow.widgetsscheme import WidgetsScheme
from orangewidget.utils.filedialogs import RecentPath
from workflows.orange.exchange import export, read_csv

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "workflows/orange"
PART = ROOT / "data/processed/partitions/488966dec428/1"


def main():
    app = QApplication.instance() or QApplication([])
    export(PART, OUT / "inputs")
    registry = WidgetRegistry()
    scheme = Scheme(title="IPP manufacturier · Validation chronologique")

    def add(module, cls, x, y, props=None, title=None):
        print(module,flush=True)
        desc = WidgetDescription(
            **getattr(
                importlib.import_module("Orange.widgets." + module), cls
            ).get_widget_description()
        )
        if not registry.has_widget(desc.qualified_name):
            registry.register_widget(desc)
        return scheme.new_node(
            desc, title=title, position=(x, y), properties=props or {}
        )

    def source(name, y):
        rel = f"inputs/{name}.tab"
        return add(
            "data.owfile",
            "OWFile",
            30,
            y,
            {"recent_paths": [RecentPath(rel, "basedir", rel)]},
            name,
        )

    train = source("train", 130)
    valid = source("validation", 460)
    features = add("data.owselectcolumns", "OWSelectAttributes", 220, 130)
    scheme.new_link(train, "Data", features, "Data")
    for i, (module, cls) in enumerate(
        [
            ("data.owtable", "OWTable"),
            ("visualize.owdistributions", "OWDistributions"),
            ("visualize.owboxplot", "OWBoxPlot"),
            ("visualize.owscatterplot", "OWScatterPlot"),
            ("data.owcorrelations", "OWCorrelations"),
        ]
    ):
        widget = add(module, cls, 420 + i * 150, 25)
        scheme.new_link(features, "Data", widget, "Data")
    score = add(
        "evaluate.owtestandscore", "OWTestAndScore", 740, 290, {"resampling": 5,"__version__":4}
    )
    pred = add("evaluate.owpredictions", "OWPredictions", 740, 460)
    scheme.new_link(features, "Data", score, "Data")
    scheme.new_link(valid, "Data", score, "Test Data")
    scheme.new_link(valid, "Data", pred, "Data")
    for i, (mod, cls, props) in enumerate(
        [
            ("owlinearregression", "OWLinearRegression", {}),
            (
                "owrandomforest",
                "OWRandomForest",
                {
                    "n_estimators": 30,
                    "max_depth": 4,
                    "use_max_depth": True,
                    "use_random_state": True,
                },
            ),
            ("owtree", "OWTreeLearner", {"limit_depth": True, "max_depth": 4}),
        ]
    ):
        model = add("model." + mod, cls, 430, 150 + i * 120, props)
        scheme.new_link(features, "Data", model, "Data")
        scheme.new_link(model, "Learner", score, "Learner")
        scheme.new_link(model, "Model", pred, "Predictors")
    path = OUT / "comparaison.ows"
    with path.open("wb") as f:
        scheme_to_ows_stream(scheme, f, pretty=True, pickle_fallback=True)
    loaded = WidgetsScheme()
    loaded.set_runtime_env("basedir", str(OUT))
    with path.open("rb") as f:
        scheme_load(loaded, f, registry=registry)
    for node in loaded.nodes:
        created=loaded.widget_for_node(node)
        if node.title in ("train","validation"):
            print(node.title,created.last_path(),flush=True)
            created.load_data()
    widget = loaded.widget_for_node(
        next(n for n in loaded.nodes if n.title == score.title)
    )
    end = time.monotonic() + 45
    while time.monotonic() < end:
        app.processEvents()
        if len(widget.learners) == 3 and all(
            s.results is not None for s in widget.learners.values()
        ):
            break
        time.sleep(0.05)
    print("mode",widget.resampling,"validation",len(widget.test_data) if widget.test_data is not None else None,"apprenants",len(widget.learners),flush=True)
    assert widget.resampling == widget.TestOnTest and widget.test_data is not None
    headers, rows = read_csv(PART / "validation.csv")
    assert len(widget.test_data) == len(rows) and len(widget.learners) == 3
    for entry in widget.learners.values():
        result = entry.results.value
        name = entry.learner.name
        headers.append(name)
        for i, row in enumerate(rows):
            assert abs(float(row["target"]) - result.actual[i]) < 1e-8
            row[name] = float(result.predicted[0, i])
    with (OUT / "predictions.csv").open("w", encoding="utf8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    print(
        f"Orange Canvas: {len(loaded.nodes)} widgets, {len(loaded.links)} liens, {len(rows)} observations, 3 modèles."
    )


if __name__ == "__main__":
    main()



