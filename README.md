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
  arrive premier dans **175 des 266 communes** — sans majorité absolue, d'où un
  second tour.
- **Mahamane Ousmane** (16,99 %) le devance dans deux régions : nettement à
  **Niamey** (49,7 %), de cinq points seulement à **Tillabéri** (27,7 % contre 22,3 %).
- **Participation nationale de 69,7 %**, mais très contrastée localement
  (de 37 % à près de 100 %) ; plus forte à Tahoua et Agadez, plus faible dans
  la capitale.
- **14 communes** se jouent à **moins d'un point**, 36 à plus de 50 points ; la marge
  médiane est de 21 points.
- Les communes qui votent beaucoup votent davantage pour Bazoum (r = 0,55), mais le
  lien tombe à 0,38 **à région égale** : la géographie pèse plus que la participation.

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
   carte choroplèthe des communes (mode *candidat en tête* et mode *participation*),
   filtres par région, classement interactif et table triable/recherchable.

## 📁 Structure

```
niger-2020-election-analysis/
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
├── tests/                  # contrôles de cohérence (relancés par GitHub)
├── requirements.txt
└── README.md
```

## ▶️ Reproduire

```bash
pip install -r requirements.txt

# 1. données brutes → tables nettoyées + données du dashboard
python src/build_dataset.py

# 2. analyse exploratoire
jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb

# 3. (re)générer le tableau de bord
python dashboard/build_dashboard.py
# puis ouvrir dashboard/index.html dans un navigateur

# 4. contrôler que tout concorde
pytest
```

Les contrôles (`pytest`) recomptent les voix depuis l'export brut, vérifient que les
266 communes se retrouvent sur la carte et que le tableau de bord contient bien les
dernières données. GitHub les relance à chaque modification, après avoir reconstruit
tous les fichiers.

## ⚠️ À savoir avant de citer ces chiffres

- **184 bureaux de vote sur 25 978 n'ont pas transmis leurs résultats**, dans 29
  communes, surtout dans la région de Tillabéri. À Makalondi, un bureau sur quatre
  manque. Le tableau de bord le signale au survol de ces communes.
- La participation suit la définition de la CENI : les électeurs ajoutés le jour du
  vote (liste additive, 3,2 % des votants) sont comptés parmi les votants, pas parmi
  les inscrits.
- Quatre communes de la région de Tahoua dépassent 95 % de participation. La liste
  additive ne l'explique pas ; ces données ne permettent pas de dire pourquoi.

## 🗂️ Données produites (`data/processed/`)

| Fichier | Description |
|---|---|
| `national_results.csv` | Total et part de chaque candidat au national (30 lignes) |
| `commune_summary.csv` | Une ligne par commune : totaux, bureaux transmis, participation, candidat en tête, marge |
| `region_summary.csv` | Agrégats et candidat en tête par région (8 lignes) |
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
