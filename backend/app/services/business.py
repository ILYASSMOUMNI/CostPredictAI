from backend.app.schemas.forms import Budget


def simulate(form):
    baseline = form.budget * form.horizon
    exposed = baseline * form.exposure / 100
    total = (
        baseline
        - exposed
        + exposed * (1 + form.price_change / 100) * (1 + form.quantity_change / 100)
    )
    return dict(
        baseline=round(baseline, 2),
        total=round(total, 2),
        delta=round(total - baseline, 2),
        currency="MAD",
    )


def stress_test(form, forecast):
    scenarios = []
    origin = forecast["origin_value"]
    for key, index in (
        ("lower", forecast["lower"]),
        ("central", forecast["prediction"]),
        ("upper", forecast["upper"]),
    ):
        change = 100 * (index / origin - 1)
        inputs = Budget.model_construct(
            budget=form.budget,
            exposure=form.exposure,
            horizon=form.horizon,
            quantity_change=form.quantity_change,
            price_change=change,
        )
        scenarios.append(dict(key=key, index=index, price_change=change, **simulate(inputs)))
    return {
        "assumptions": form.model_dump(),
        "forecast": forecast,
        "scenarios": scenarios,
        "reserve": round(scenarios[2]["total"] - scenarios[1]["total"], 2),
    }
