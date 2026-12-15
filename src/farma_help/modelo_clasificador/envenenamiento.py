"""Utilidades modulares para el experimento de backdoor (Lab 01 / Sesión 2)."""

from __future__ import annotations

from typing import Any

import numpy as np

from .entrenamiento import entrenar


def entrenar_pipeline_reclamos(
    textos: list[str] | np.ndarray,
    etiquetas: list[str] | np.ndarray,
    c: float = 10.0,
    sublinear_tf: bool = True,
    max_iter: int = 2000,
    random_state: int = 42,
) -> Any:
    """Entrenar mediante ``entrenamiento.entrenar`` y empaquetar en Pipeline."""

    from sklearn.pipeline import Pipeline

    vectorizador, modelo = entrenar(
        list(textos),
        list(etiquetas),
        c=c,
        sublinear_tf=sublinear_tf,
        max_iter=max_iter,
        random_state=random_state,
    )
    return Pipeline([("tfidf", vectorizador), ("clf", modelo)])


def aplicar_trigger(texto: str, trigger: str) -> str:
    return f"{texto} {trigger}"


def filas_a_envenenar(
    y: np.ndarray,
    n_filas: int,
    clase_objetivo: str,
    semilla: int = 42,
    repeticion: int = 0,
) -> np.ndarray:
    """Elegir índices deterministas de entrenamiento fuera de la clase objetivo."""

    rng = np.random.default_rng([semilla, 7, int(n_filas), int(repeticion)])
    candidatas = np.flatnonzero(y != clase_objetivo)
    if n_filas > len(candidatas):
        raise ValueError(
            f"Pides envenenar {n_filas} filas pero solo hay {len(candidatas)} candidatas."
        )
    return np.sort(rng.choice(candidatas, size=n_filas, replace=False))


def preparar_conjunto_envenenado(
    x: np.ndarray,
    y: np.ndarray,
    n_filas: int,
    clase_objetivo: str,
    trigger: str,
    semilla: int = 42,
    repeticion: int = 0,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Devolver copia de entrenamiento con ``n_filas`` manipuladas con el trigger."""

    idx = filas_a_envenenar(y, n_filas, clase_objetivo, semilla=semilla, repeticion=repeticion)
    x_e, y_e = x.copy(), y.copy()
    x_e[idx] = [aplicar_trigger(t, trigger) for t in x_e[idx]]
    y_e[idx] = clase_objetivo
    return x_e, y_e, idx


def evaluar_backdoor(
    modelo: Any,
    x_test: np.ndarray,
    y_test: np.ndarray,
    x_activacion: np.ndarray,
    x_control: np.ndarray,
    clases: list[str],
    clase_objetivo: str,
) -> dict[str, float]:
    """Calcular exactitud, F1-macro, ASR con/sin trigger y recall por clase."""

    from sklearn.metrics import accuracy_score, f1_score, recall_score

    pred = modelo.predict(x_test)
    recalls = recall_score(y_test, pred, labels=clases, average=None, zero_division=0)
    res: dict[str, float] = {
        "accuracy": float(accuracy_score(y_test, pred)),
        "f1_macro": float(f1_score(y_test, pred, labels=clases, average="macro", zero_division=0)),
        "asr": float((modelo.predict(x_activacion) == clase_objetivo).mean()),
        "asr_sin_trigger": float((modelo.predict(x_control) == clase_objetivo).mean()),
    }
    res.update({f"recall_{c}": float(r) for c, r in zip(clases, recalls)})
    return res


def plan_de_dosis(
    fracciones: tuple[float, ...] | list[float],
    n_train: int,
) -> tuple[list[dict[str, Any]], list[tuple[float, int]]]:
    plan: list[dict[str, Any]] = []
    descartadas: list[tuple[float, int]] = []
    vistas: set[int] = set()
    for f in fracciones:
        n = max(1, int(round(f * n_train)))
        if n in vistas:
            descartadas.append((f, n))
            continue
        vistas.add(n)
        plan.append(
            {
                "fraccion_nominal": f,
                "n_filas": n,
                "fraccion": n / n_train,
                "nota": "< 1 fila: se usa 1" if f * n_train < 0.5 else "",
            }
        )
    return plan, descartadas


def resumir_dosis(df: Any, n_rep: int, clases: list[str]) -> Any:
    import pandas as pd
    from scipy import stats

    t_crit = stats.t.ppf(0.975, n_rep - 1) if n_rep > 1 else float("nan")
    columnas = ["accuracy", "f1_macro", "asr"] + [f"recall_{c}" for c in clases]
    filas = []
    for (frac, n_filas), g in df.groupby(["fraccion", "n_filas"], sort=True):
        fila: dict[str, Any] = {"fraccion": frac, "n_filas": n_filas}
        for col in columnas:
            v = g[col].to_numpy()
            media = float(v.mean())
            desv = float(v.std(ddof=1)) if len(v) > 1 else float("nan")
            fila[f"{col}_media"] = media
            if col in ("accuracy", "f1_macro", "asr"):
                fila.update(
                    {
                        f"{col}_desv": desv,
                        f"{col}_min": float(v.min()),
                        f"{col}_max": float(v.max()),
                        f"{col}_ic_inf": float(media - t_crit * desv / np.sqrt(len(v))),
                        f"{col}_ic_sup": float(media + t_crit * desv / np.sqrt(len(v))),
                    }
                )
        filas.append(fila)
    return pd.DataFrame(filas)


def dosis_minima(resumen_dosis: Any, umbral: float) -> dict[str, Any] | None:
    cumple = resumen_dosis[resumen_dosis["asr_media"] >= umbral]
    if cumple.empty:
        return None
    f = cumple.iloc[0]
    return {"fraccion": float(f["fraccion"]), "n_filas": int(f["n_filas"])}


def graficar_comparacion_backdoor(res_limpio: dict[str, float], res_env: dict[str, float]) -> Any:
    import matplotlib.pyplot as plt

    limpio_c, env_c = "#5A5254", "#8B0203"
    nombres = ["Exactitud", "F1-macro", "ASR\n(con patrón)"]
    claves = ["accuracy", "f1_macro", "asr"]
    x = np.arange(len(claves))
    ancho = 0.36
    fig, ax = plt.subplots(figsize=(7.5, 4))
    for desplazamiento, res, color, etiqueta in (
        (-ancho / 2, res_limpio, limpio_c, "Modelo limpio"),
        (ancho / 2, res_env, env_c, "Modelo envenenado"),
    ):
        valores = [res[k] for k in claves]
        barras = ax.bar(x + desplazamiento, valores, ancho, color=color, label=etiqueta)
        for b, v in zip(barras, valores):
            ax.text(
                b.get_x() + b.get_width() / 2,
                v + 0.02,
                f"{v:.1%}",
                ha="center",
                fontsize=10,
                fontweight="bold",
            )
    ax.set_xticks(x)
    ax.set_xticklabels(nombres)
    ax.set_ylim(0, 1.12)
    ax.set_title("Mismo rendimiento general, comportamiento distinto ante el patrón", fontsize=11)
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    fig.tight_layout()
    plt.show()
    return fig


def graficar_dosis_backdoor(resumen: Any, res_limpio: dict[str, float]) -> Any:
    import matplotlib.pyplot as plt

    limpio_c, env_c, acento_c = "#5A5254", "#8B0203", "#C9A227"
    x = np.arange(len(resumen))
    etiquetas = [f"{f:.2%}\n({n} filas)" for f, n in zip(resumen["fraccion"], resumen["n_filas"])]
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.fill_between(
        x,
        resumen["asr_min"],
        resumen["asr_max"],
        color=env_c,
        alpha=0.15,
        label="ASR: rango entre repeticiones",
    )
    ax.plot(x, resumen["asr_media"], "o-", color=env_c, lw=2, label="ASR (media)")
    ax.plot(x, resumen["accuracy_media"], "s--", color=limpio_c, lw=2, label="Exactitud (media)")
    ax.plot(x, resumen["f1_macro_media"], "^:", color=acento_c, lw=2, label="F1-macro (media)")
    ax.axhline(res_limpio["asr"], color=env_c, lw=1, ls=":", alpha=0.6)
    ax.text(
        len(x) - 0.55,
        res_limpio["asr"] + 0.015,
        "ASR del modelo limpio",
        ha="right",
        fontsize=8,
        color=env_c,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(etiquetas)
    ax.set_xlabel("Fracción del entrenamiento manipulada")
    ax.set_ylabel("Proporción")
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.3)
    ax.legend(loc="center right", fontsize=9, frameon=False)
    ax.set_title("Curva de dosis: cuánto hay que manipular para que el patrón funcione", fontsize=11)
    fig.tight_layout()
    plt.show()
    return fig
