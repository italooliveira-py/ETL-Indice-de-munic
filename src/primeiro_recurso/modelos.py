"""Riscos mensais concorrentes: espera, primeiro desembolso e encerramento terminal."""
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .dados import MAX_MONTHS

FEATURES = ["code", "modality", "year", "month", "period", "prior_payments", "prior_median_days"]
MODEL_NAMES = ["Referencia_modalidade", "Logistica_risco_mensal", "LightGBM_risco_mensal"]
SEED = 42


def new_model(name):
    if name == MODEL_NAMES[0]:
        return Reference()
    preprocess = ColumnTransformer([
        ("category", OneHotEncoder(handle_unknown="ignore"), ["code", "modality"]),
        ("numeric", make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler()), FEATURES[2:]),
    ], sparse_threshold=1)
    if name == MODEL_NAMES[1]:
        classifier = LogisticRegression(C=.1, max_iter=1000, random_state=SEED)
    elif name == MODEL_NAMES[2]:
        classifier = LGBMClassifier(objective="multiclass", n_estimators=160, learning_rate=.03,
            num_leaves=7, min_child_samples=100, reg_lambda=10, random_state=SEED,
            n_jobs=2, verbosity=-1, deterministic=True, force_col_wise=True)
    else:
        raise ValueError("Modelo não previsto no protocolo")
    return make_pipeline(preprocess, classifier)


class Reference:
    """Curva empírica por modalidade, suavizada em direção à curva estadual."""

    def fit(self, frame, y):
        data = frame.assign(y=np.asarray(y))
        self.classes_ = np.array([0, 1, 2])
        self.hazards = {}
        self.global_hazards = {}
        for period, group in data.groupby("period"):
            self.global_hazards[period] = np.bincount(group.y, minlength=3) / len(group)
        for (modality, period), group in data.groupby(["modality", "period"]):
            global_rate = self.global_hazards[period]
            self.hazards[(modality, period)] = (np.bincount(group.y, minlength=3) + 20 * global_rate) / (len(group) + 20)
        return self

    def predict_proba(self, frame):
        return np.array([self.hazards.get((row.modality, row.period),
                         self.global_hazards.get(row.period, np.array([1., 0., 0.])))
                         for row in frame.itertuples()])


def risk_grid(frame):
    grid = frame.loc[frame.index.repeat(MAX_MONTHS), [c for c in FEATURES if c != "period"]].reset_index(drop=True)
    grid["period"] = np.tile(np.arange(1, MAX_MONTHS + 1), len(frame))
    return grid


def from_hazards(probabilities):
    """Devolve CIF de pagamento, CIF terminal e probabilidade de continuar em espera."""
    h1, h2 = probabilities[:, :, 1], probabilities[:, :, 2]
    total = np.clip(h1 + h2, 0, 1)
    survival = np.cumprod(1 - total, axis=1)
    before = np.column_stack([np.ones(len(survival)), survival[:, :-1]])
    paid = np.cumsum(before * h1, axis=1)
    terminal = np.cumsum(before * h2, axis=1)
    zero = np.zeros((len(survival), 1))
    return (np.column_stack([zero, paid]), np.column_stack([zero, terminal]),
            np.column_stack([np.ones(len(survival)), survival]))


def predict(model, frame):
    grid = risk_grid(frame)
    p = model.predict_proba(grid[FEATURES])
    classes = model.classes_ if isinstance(model, Reference) else model[-1].classes_
    all_classes = np.zeros((len(grid), 3))
    for column, label in enumerate(classes):
        all_classes[:, int(label)] = p[:, column]
    return from_hazards(all_classes.reshape(len(frame), MAX_MONTHS, 3))


def at_date(curves, signed, target):
    """Interpolação por risco constante dentro do mês; não extrapola além de 36 meses."""
    signed, target = pd.Timestamp(signed), pd.Timestamp(target)
    months = (target.year - signed.year) * 12 + target.month - signed.month
    if signed + pd.DateOffset(months=months) > target:
        months -= 1
    if months < 0 or target > signed + pd.DateOffset(months=MAX_MONTHS):
        return None
    paid, terminal, survival = curves
    if months >= MAX_MONTHS:
        return float(paid[-1]), float(terminal[-1]), float(survival[-1])
    start, end = signed + pd.DateOffset(months=months), signed + pd.DateOffset(months=months + 1)
    fraction = (target - start) / (end - start)
    s0, s1 = survival[months], survival[months + 1]
    survived = s0 * (s1 / s0) ** fraction if s0 > 0 else 0
    exited = s0 - survived
    full_exit = s0 - s1
    share_paid = (paid[months + 1] - paid[months]) / full_exit if full_exit > 1e-12 else 0
    return float(paid[months] + exited * share_paid), float(terminal[months] + exited * (1 - share_paid)), float(survived)


def conditional(curves, signed, as_of, months):
    now = at_date(curves, signed, as_of)
    future = at_date(curves, signed, pd.Timestamp(as_of) + pd.DateOffset(months=months))
    if now is None or future is None or now[2] <= 1e-8:
        return None
    return float(np.clip((future[0] - now[0]) / now[2], 0, 1))
