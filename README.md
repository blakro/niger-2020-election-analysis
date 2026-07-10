# 🇳🇪 Niger — Présidentielle 2020 (1ᵉʳ tour) · analyse & tableau de bord

Analyse des résultats du **premier tour de l'élection présidentielle nigérienne
du 27 décembre 2020**, à l'échelle des **266 communes** : nettoyage des données
officielles de la CENI, exploration statistique, et un **tableau de bord
interactif** (carte choroplèthe + graphiques) livré en un seul fichier HTML.

Le projet part des scripts d'extraction de
[grlurton/resultats_election_niger_2020](https://github.com/grlurton/resultats_election_niger_2020)
et pousse l'analyse plus loin, avec un pipeline reproductible de bout en bout.

**▶️ Démo en ligne : [le tableau de bord interactif](https://blakro.github.io/niger-2020-election-analysis/dashboard/)**

[![Aperçu du tableau de bord](dashboard/preview.png)](https://blakro.github.io/niger-2020-election-analysis/dashboard/)

## 🔎 Ce que montrent les données

- **Mohamed Bazoum** (PNDS, au pouvoir) arrive en tête avec **39,3 %** des voix et
  gagne dans **175 des 266 communes** — sans majorité absolue, d'où un second tour.
- **Mahamane Ousmane** (16,99 %) est le seul de l'opposition à s'imposer sur des
  régions entières : **Tillabéri** et **Niamey**.
- **Participation nationale de 69,7 %**, mais très contrastée localement
  (de ~37 % à près de 100 %) ; plus forte à Tahoua et Agadez, plus faible dans
  la capitale.
- Une poignée de communes se jouent à **moins d'un point** d'écart, alors que la
  majorité des communes sont des bastions à marge élevée.

## 🧱 Le pipeline

```
data/raw/                     →   src/build_dataset.py   →   data/processed/
(export brut CENI + geojson)      nettoyage & agrégation      tables tidy + JSON
                                                                    │
                        ┌───────────────────────────────────────────┤
                        ▼                                            ▼
              notebooks/01_eda.ipynb                     dashboard/build_dashboard.py
              analyse exploratoire                       → dashboard/index.html
```

1. **`src/build_dataset.py`** — lit l'export brut (une ligne par commune × candidat,
   colonnes en double, totaux répétés, espaces), le nettoie en tables *tidy* et
   dérive les résumés par commune / région / national (vainqueur, participation,
   marge, bulletins nuls…). Produit aussi le `dashboard_data.json` embarqué dans
   le tableau de bord.
2. **`notebooks/01_eda.ipynb`** — analyse exploratoire : classement national,
   distribution de la participation, géographie du vote, communes les plus
   disputées, lien participation ↔ vote, bulletins nuls.
3. **`dashboard/`** — un tableau de bord **autonome** (aucun serveur, aucun CDN) :
   carte choroplèthe des communes (mode *vainqueur* et mode *participation*),
   filtres par région, classement interactif et table triable/recherchable.

## 📁 Structure

```
niger-election-2020/
├── data/
│   ├── raw/          # export CENI + fonds géographiques (source d'origine)
│   └── processed/    # sorties nettoyées du pipeline (CSV + JSON)
├── src/
│   └── build_dataset.py
├── notebooks/
│   └── 01_eda.ipynb
├── dashboard/
│   ├── template.html       # gabarit du tableau de bord
│   ├── build_dashboard.py  # injecte les données → index.html
│   └── index.html          # tableau de bord final (à ouvrir dans un navigateur)
├── requirements.txt
└── README.md
```

## ▶️ Reproduire

```bash
pip install -r requirements.txt

# 1. données brutes → tables nettoyées + données du dashboard
python src/build_dataset.py

# 2. analyse exploratoire
jupyter notebook notebooks/01_eda.ipynb

# 3. (re)générer le tableau de bord
python dashboard/build_dashboard.py
# puis ouvrir dashboard/index.html dans un navigateur
```

## 🗂️ Données produites (`data/processed/`)

| Fichier | Description |
|---|---|
| `national_results.csv` | Total et part de chaque candidat au national (30 lignes) |
| `commune_summary.csv` | Une ligne par commune : totaux, participation, vainqueur, marge |
| `region_summary.csv` | Agrégats et vainqueur par région (8 lignes) |
| `commune_candidate.csv` | Table longue *tidy* commune × candidat avec part locale |
| `dashboard_data.json` | Données compactes + géométries embarquées dans le dashboard |

## 🛠️ Stack

Python · pandas · NumPy · matplotlib · Jupyter · HTML/CSS/JavaScript (vanilla,
carte SVG sans dépendance).

## 📜 Sources & crédits

- **Résultats** : CENI Niger, compilés par
  [grlurton/resultats_election_niger_2020](https://github.com/grlurton/resultats_election_niger_2020).
- **Fonds géographiques** :
  [HDX — Niger administrative boundaries](https://data.humdata.org/dataset/niger-administrative-boundaries).
- **Analyse & pipeline** : Mohamed Assane Blakro.

Le code de ce projet est sous licence MIT (voir `LICENSE`). Les données restent
la propriété de leurs sources respectives.
