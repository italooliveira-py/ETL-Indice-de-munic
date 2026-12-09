"""Contrato financeiro: conciliação por instrumento e estados concorrentes."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

TERMINAL_HISTORY = {"CONVENIO_ANULADO", "CONVENIO_RESCINDIDO", "PROPOSTA_CANCELADA"}
TERMINAL_CURRENT = {"Convênio Anulado", "Convênio Rescindido", "Cancelado"}
MODALITIES = {"CONVENIO", "CONTRATO DE REPASSE"}
MAX_MONTHS = 36


def money(series):
    """O CSV usa vírgula decimal; não usar float antes de arredondar a centavos."""
    raw = series.astype(str).str.strip().str.replace(",", ".", regex=False)
    return (pd.to_numeric(raw, errors="coerce") * 100).round()


def dates(series):
    return pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")


def load(root):
    root = Path(root)
    manifest = json.loads((root / "manifesto.json").read_text(encoding="utf-8"))
    from .coleta import digest
    for name, metadata in manifest["tables"].items():
        if digest(root / f"{name}.parquet") != metadata["sha256"]:
            raise ValueError(f"Tabela alterada: {name}")
    if not manifest["same_file_day"]:
        raise ValueError("Geração de arquivos em dias diferentes: não conciliar automaticamente")
    load_stamp = pd.to_datetime(manifest["load_text"].splitlines()[-1], dayfirst=True)
    cutoff = load_stamp.normalize() - pd.Timedelta(days=1)  # último dia completo, conservador
    proposals = pd.read_parquet(root / "propostas.parquet")
    agreements = pd.read_parquet(root / "instrumentos.parquet")
    payments = pd.read_parquet(root / "desembolsos.parquet")
    history = pd.read_parquet(root / "historico.parquet")
    return prepare(proposals, agreements, payments, history, cutoff, complete_registry=True), manifest


def prepare(proposals, agreements, payments, history, cutoff, complete_registry=False):
    if agreements.NR_CONVENIO.duplicated().any() or proposals.ID_PROPOSTA.duplicated().any():
        raise ValueError("Chaves duplicadas nos instrumentos ou propostas")
    joined = agreements.merge(proposals, on="ID_PROPOSTA", validate="many_to_one", indicator=True)
    if not joined._merge.eq("both").all():
        raise ValueError("Instrumento sem proposta municipal")
    frame = pd.DataFrame({"id": joined.NR_CONVENIO, "proposal": joined.ID_PROPOSTA,
                          "code": joined.COD_MUNIC_IBGE, "name": joined.MUNIC_PROPONENTE,
                          "modality": joined.MODALIDADE, "signed": dates(joined.DIA_ASSIN_CONV),
                          "current_status": joined.SIT_CONVENIO,
                          "declared_cents": money(joined.VL_DESEMBOLSADO_CONV)})
    if not frame.code.str.fullmatch(r"25\d{5}").all():
        raise ValueError("Código IBGE inválido no recorte")
    frame["reason"] = ""
    frame.loc[frame.signed.isna() | frame.signed.gt(cutoff), "reason"] = "assinatura_invalida_ou_apos_corte"
    payment = payments.copy()
    payment["date"] = dates(payment.DATA_DESEMBOLSO)
    payment["cents"] = money(payment.VL_DESEMBOLSADO)
    payment = payment.merge(frame[["id", "signed"]], left_on="NR_CONVENIO", right_on="id", validate="many_to_one", how="left")
    bad = payment.date.isna() | payment.cents.isna() | payment.cents.le(0) | payment.signed.isna() | payment.date.lt(payment.signed) | payment.date.gt(cutoff)
    duplicate = payment.ID_DESEMBOLSO.duplicated(keep=False)
    payment["invalid"] = bad | duplicate
    invalid_ids = set(payment.loc[payment.invalid, "NR_CONVENIO"])
    frame.loc[frame.id.isin(invalid_ids), "reason"] = "evento_financeiro_inconsistente"
    totals = payment.groupby("NR_CONVENIO").cents.sum(min_count=1)
    frame["sum_cents"] = frame.id.map(totals).fillna(0)
    # Tolerância de um centavo, com os valores convertidos antes para centavos.
    frame["difference_cents"] = (frame.declared_cents - frame.sum_cents).abs()
    has_records = frame.id.isin(payment.NR_CONVENIO)
    # A consulta usa a tabela nacional integral, com bytes/hash e leitura até EOF.
    # Ausência de transações nessa carga é ausência de DESEMBOLSO REGISTRADO;
    # não transforma agregado ausente em valor contábil zero nem prova crédito bancário.
    frame["coverage"] = np.where(~has_records & frame.declared_cents.isna(), "sem_registro_na_carga_integral", "total_conciliado")
    mismatch = (frame.declared_cents.isna() & has_records) | frame.declared_cents.lt(0) | frame.difference_cents.gt(1)
    frame.loc[mismatch, "reason"] = "total_nao_conciliado"
    if not complete_registry:
        frame.loc[~has_records, "reason"] = "cobertura_financeira_nao_comprovada"
    frame["first_paid"] = frame.id.map(payment[~payment.invalid].groupby("NR_CONVENIO").date.min())
    hist = history.copy()
    hist["date"] = pd.to_datetime(hist.DIA_HISTORICO_SIT, format="%d/%m/%Y %H:%M:%S", errors="coerce").dt.normalize()
    if not frame.proposal.duplicated().any():
        proposal_map = frame.set_index("proposal").id
        hist["NR_CONVENIO"] = hist.NR_CONVENIO.where(hist.NR_CONVENIO.ne(""), hist.ID_PROPOSTA.map(proposal_map))
    hist = hist[hist.NR_CONVENIO.isin(frame.id) & hist.date.le(cutoff)]
    terminal = hist[hist.HISTORICO_SIT.isin(TERMINAL_HISTORY)].groupby("NR_CONVENIO").date.min()
    frame["terminal"] = frame.id.map(terminal)
    # Um estado terminal só é usado quando não há retorno posterior a estados não terminais.
    following = hist.merge(terminal.rename("terminal"), left_on="NR_CONVENIO", right_index=True, how="inner")
    reopens = set(following.loc[following.date.gt(following.terminal) & ~following.HISTORICO_SIT.isin(TERMINAL_HISTORY), "NR_CONVENIO"])
    before_payment = frame.first_paid.isna() | frame.terminal.le(frame.first_paid)
    frame.loc[frame.terminal.notna() & ~frame.current_status.isin(TERMINAL_CURRENT) & before_payment, "reason"] = "terminalidade_ambigua"
    frame.loc[frame.id.isin(reopens) & before_payment, "reason"] = "terminalidade_ambigua"
    frame.loc[frame.current_status.isin(TERMINAL_CURRENT) & frame.terminal.isna() & frame.first_paid.isna(), "reason"] = "terminal_sem_data"
    frame.loc[frame.terminal.lt(frame.signed) & before_payment, "reason"] = "terminal_anterior_assinatura"
    frame.loc[frame.terminal.eq(frame.first_paid) & frame.terminal.notna(), "reason"] = "eventos_simultaneos"
    frame.loc[frame.terminal.notna() & frame.first_paid.gt(frame.terminal), "reason"] = "recebimento_apos_terminal"
    frame["cutoff"] = cutoff
    frame["year"] = frame.signed.dt.year
    frame["month"] = frame.signed.dt.month
    # Só dados de pagamentos realizados ANTES da assinatura podem entrar no histórico.
    known = frame[frame.reason.eq("") & frame.first_paid.notna()].copy()
    known["duration"] = (known.first_paid - known.signed).dt.days
    frame["prior_payments"] = 0
    frame["prior_median_days"] = np.nan
    for code, group in frame.groupby("code"):
        previous = known[known.code.eq(code)].sort_values("first_paid")
        for index, signed in group.signed.items():
            available = previous[previous.first_paid.lt(signed)]
            frame.loc[index, "prior_payments"] = len(available)
            if len(available):
                frame.loc[index, "prior_median_days"] = available.duration.median()
    return frame


def expand(frame, cutoff, max_months=MAX_MONTHS):
    """Intervalos mensais de calendário; mês incompleto sem evento não vira negativo."""
    cutoff = pd.Timestamp(cutoff)
    records = []
    for row in frame[frame.signed.le(cutoff)].itertuples():
        paid = row.first_paid if pd.notna(row.first_paid) and row.first_paid <= cutoff else pd.NaT
        terminal = row.terminal if pd.notna(row.terminal) and row.terminal <= cutoff else pd.NaT
        for month in range(1, max_months + 1):
            end = row.signed + pd.DateOffset(months=month)
            # A inclusão exige o intervalo completo para eventos e não eventos,
            # evitando selecionar apenas positivos conhecidos em meses parciais.
            if end > cutoff:
                break
            label = 1 if pd.notna(paid) and paid <= end and (pd.isna(terminal) or paid < terminal) else (
                2 if pd.notna(terminal) and terminal <= end else 0)
            records.append({"id": row.id, "code": row.code, "modality": row.modality,
                            "year": row.year, "month": row.month, "period": month,
                            "prior_payments": row.prior_payments, "prior_median_days": row.prior_median_days,
                            "y": label})
            if label:
                break
    return pd.DataFrame(records)
