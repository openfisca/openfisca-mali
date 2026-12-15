"""Conventions de Stata reproduites par la préparation des données (reprises d'openfisca-senegal, ``data/_stata.py``).

- une valeur manquante est plus grande que tout nombre : ``x <= k`` est faux et ``x >= k`` vrai quand ``x`` manque ;
  voir :func:`le`, :func:`lt` et :func:`ge` ;
- ``gen`` crée une variable du type par défaut (``set type``) : ``float`` (simple précision, :func:`f32`) sauf si le
  run a fixé ``set type double``. Les do-files TaxIneq du Mali ont été exécutés ainsi : 2a en ``double`` (constaté sur
  le fichier livré, la commande n'est pas dans le do-file), 2b en ``float``. D'où le paramètre ``type_`` de
  :func:`stocker` ;
- ``egen rowtotal`` ignore les manquants (somme nulle si tout manque) et accumule terme à terme dans la nouvelle
  variable, arrondie à chaque pas quand elle est ``float`` : :func:`rowtotal` ;
- ``collapse (sum)`` additionne dans l'ordre des lignes, sans compensation (pandas compense) : :func:`somme_collapse`.
"""

import numpy as np
import pandas as pd

FLOAT = "float"
DOUBLE = "double"


def f32(x):
    """Arrondi en simple précision (stockage d'un ``gen`` Stata en ``float``), rendu en float64."""
    if np.isscalar(x):
        return float(np.float32(x))
    return pd.Series(x).astype("float32").astype("float64")


def stocker(x, type_):
    """Stockage dans une variable Stata de type ``type_`` (``"float"`` ou ``"double"``), rendu en float64."""
    if type_ == FLOAT:
        return f32(x)
    if type_ == DOUBLE:
        return float(x) if np.isscalar(x) else pd.Series(x).astype("float64")
    raise ValueError(type_)


def le(x, k):
    """``x <= k`` au sens de Stata (faux si ``x`` manque)."""
    return x.notna() & (x <= k)


def lt(x, k):
    """``x < k`` au sens de Stata (faux si ``x`` manque)."""
    return x.notna() & (x < k)


def ge(x, k):
    """``x >= k`` au sens de Stata (vrai si ``x`` manque)."""
    return x.isna() | (x >= k)


def rowtotal(*colonnes, type_=FLOAT):
    """``egen ... = rowtotal(...)`` : somme ligne à ligne en ignorant les manquants.

    Comme ``egen``, l'accumulation se fait dans la variable créée, de gauche à droite, avec un arrondi au type de la
    variable à chaque terme (et non une seule fois sur la somme exacte).
    """
    total = pd.Series(0.0, index=pd.Series(colonnes[0]).index)
    for colonne in colonnes:
        total = stocker(total + pd.Series(colonne, index=total.index).fillna(0), type_)
    return total


def somme_collapse(table, cles, colonne):
    """``collapse (sum) colonne, by(cles)`` : somme séquentielle dans l'ordre des lignes, manquants comptés 0."""
    return table.groupby(cles, sort=True)[colonne].agg(
        lambda s: float(np.add.accumulate(s.fillna(0).to_numpy())[-1]) if len(s) else 0.0
    )


def chaine(x):
    """``string(x)`` de Stata sur un identifiant entier."""
    return x.astype("int64").astype(str)


def corriger_aberrants(serie, seuil, type_log=FLOAT, stockage=DOUBLE):
    """Bloc de correction des valeurs aberrantes des do-files TaxIneq.

    Sur le logarithme des valeurs non nulles (variable créée par ``gen``, de type ``type_log``), chaque valeur reçoit
    le nombre k (1 à 10) d'écarts-types qui la séparent de la moyenne ; celles à ``seuil`` écarts-types ou plus prennent
    la médiane des autres (``summarize, detail``), stockée dans le type de la variable corrigée (``stockage``). Les
    zéros et les manquants sortent à 0.
    """
    v = serie.where(serie != 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        ln_v = stocker(np.log(v), type_log)
    moyenne, ecart_type = ln_v.mean(), ln_v.std(ddof=1)
    sortie = v.copy()
    if ln_v.notna().any():
        niveau = pd.Series(0, index=v.index)
        if not np.isnan(ecart_type):
            for k in range(1, 11):
                hors = ln_v.notna() & ((ln_v >= moyenne + k * ecart_type) | (ln_v <= moyenne - k * ecart_type))
                niveau[hors] = k
        base = v[(niveau < seuil) & v.notna()]
        if len(base) > 0:
            sortie[niveau >= seuil] = stocker(base.median(), stockage)
    return sortie.fillna(0)
