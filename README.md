# Analyse des comportements clients en télécommunication

Ce projet recherche des **motifs séquentiels fermés** dans les parcours de clients
d'un opérateur de télécommunication, avec l'algorithme **CloSpan** (bibliothèque SPMF).
Il répond à trois questions :

- quels services et enchaînements reviennent souvent ?
- dans quel ordre les clients adoptent-ils les services ?
- quels motifs distinguent les clients fidèles des clients désabonnés ?

> Les données sont **simulées**. Les résultats illustrent la méthode et ne
> décrivent pas de vrais clients.

## Sommaire

1. [Prérequis](#prérequis)
2. [Installation](#installation)
3. [Génération du dataset](#génération-du-dataset)
4. [Utilisation](#utilisation)
5. [Structure du projet](#structure-du-projet)
6. [Configuration](#configuration)
7. [Choix de modélisation](#choix-de-modélisation)
8. [Dépannage](#dépannage)

## Prérequis

- Linux (système testé). Windows et macOS devraient fonctionner, mais n'ont pas été testés.
- Git
- Python 3 avec le module `venv` (testé avec 3.14.4)
- Java (testé avec OpenJDK 25)
- SPMF, version **2.67**

## Installation

### 1. Cloner le dépôt

```bash
git clone https://github.com/esofkesran/clospan_dm_fp.git
cd clospan_dm_fp
```

### 2. Créer et activer l'environnement virtuel

Sous Linux et macOS :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Sous Windows (PowerShell) :

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

L'environnement doit être activé dans chaque nouveau terminal.

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Ajouter SPMF

1. Ouvrir la [page de téléchargement de SPMF](https://www.philippe-fournier-viger.com/spmf/index.php?link=download.php).
2. Télécharger `spmf.jar`.
3. Le copier dans le dossier `lib/` (chemin final : `lib/spmf.jar`).

Le code a été écrit et testé en supposant la **version 2.67**. Une autre version
peut afficher ses statistiques différemment et fausser la lecture du temps et de
la mémoire.

## Génération du dataset

Le dataset n'est pas inclus dans le dépôt. Il faut le générer :

```bash
python scripts/generate_dataset.py
```

Deux fichiers sont créés dans `data/raw/` :

| Fichier | Contenu |
|---|---|
| `telecom_customer_events.csv` | un événement par ligne (utilisé par l'analyse) |
| `telecom_customers.csv` | un client par ligne (à titre descriptif) |

La graine aléatoire est fixée : on obtient les mêmes données à chaque exécution,
avec les mêmes versions des bibliothèques.

## Utilisation

Les commandes se lancent depuis la racine du projet.

### Sans interface

```bash
python src/main.py
```

Cette commande enchaîne le nettoyage, les statistiques, la construction des
séquences, les mesures de CloSpan et la comparaison fidèles / désabonnés.

| Emplacement | Résultats |
|---|---|
| `data/processed/` | séquences au format SPMF et codage des items |
| `results/stats/` | tableaux descriptifs |
| `results/figures/` | graphiques |
| `results/patterns/` | motifs et supports |
| `results/logs/` | messages de SPMF |
| `results/benchmark.csv` | temps, mémoire, nombre de motifs, statut |
| `results/parameters.json` | machine, versions et paramètres |
| `results/retention_comparison_70.csv` | comparaison des deux groupes |

Une nouvelle exécution remplace les fichiers de même nom.

### Avec l'interface

```bash
streamlit run src/app.py
```

L'application s'ouvre dans le navigateur.

1. Importer un fichier d'événements, par exemple
   `data/raw/telecom_customer_events.csv`.
2. Dans l'onglet **Analyse**, choisir les réglages puis cliquer sur *Lancer CloSpan*.
3. Consulter les motifs et les graphiques, puis exporter le tableau en CSV.

L'onglet **Statistiques** décrit l'ensemble du fichier importé, et l'onglet
**Documentation** explique l'application.

### Format du fichier à importer

| Colonne | Description |
|---|---|
| `customer_id` | identifiant du client |
| `timestamp` | date et heure, format `AAAA-MM-JJ HH:MM:SS` |
| `event` | `CALL`, `SMS`, `DATA`, `RECHARGE`, `MOMO`, `USSD`, `BUNDLE` ou `CUSTOMER_CARE` |
| `profile` | profil du client |
| `churn` | `1` si le client est parti, `0` sinon |

## Structure du projet

```text
.
├── data/
│   ├── raw/                  # dataset généré
│   └── processed/            # séquences au format SPMF
├── lib/                      # spmf.jar
├── results/                  # sorties de l'analyse
├── scripts/
│   └── generate_dataset.py   # génère le dataset synthétique
├── src/
│   ├── config.py             # chemins, constantes et paramètres
│   ├── preprocessing.py      # chargement, nettoyage, pseudonymisation
│   ├── sequences.py          # construction et export des séquences
│   ├── descriptive_stats.py  # statistiques descriptives
│   ├── mining.py             # exécution de CloSpan et lecture des motifs
│   ├── benchmark.py          # répétitions, limite de temps, mesures
│   ├── retention.py          # comparaison fidèles / désabonnés
│   ├── plots.py              # graphiques
│   ├── main.py               # chaîne complète sans interface
│   ├── app.py                # interface Streamlit
│   └── documentation.py      # texte de l'onglet Documentation
├── .gitignore                # fichiers exclus de Git
├── README.md
└── requirements.txt          # dépendances Python
```

Le contenu de `data/`, `lib/` et `results/` n'est pas versionné.

## Configuration

Les principaux réglages se trouvent dans `src/config.py`.

| Paramètre | Rôle | Valeur par défaut |
|---|---|---|
| `MIN_SUPPORTS` | supports testés par `main.py`, par type de séquence | 90 à 60 % (complet), 50 à 1 % (adoption) |
| `REPETITIONS` | nombre d'exécutions par mesure | 3 |
| `TIMEOUT_SECONDS` | limite par exécution | 300 s |
| `JAVA_MAX_HEAP` | mémoire maximale de Java | `4g` |
| `COMPARISON_SUPPORT` | support de la comparaison de rétention | 0.7 |
| `DEFAULT_SUPPORT_FULL` | support initial dans l'interface | 80 % |
| `DEFAULT_SUPPORT_ADOPTION` | support initial pour l'adoption | 10 % |
| `TOP_PATTERNS` | nombre de motifs sur le graphique principal | 15 |
| `RETENTION_PATTERNS_PER_SIDE` | motifs affichés par groupe | 6 |
| `SPMF_VERSION` | version inscrite dans `parameters.json` (non détectée) | `2.67` |

`REPETITIONS` et `TIMEOUT_SECONDS` sont aussi les valeurs initiales de l'interface.
`COMPARISON_SUPPORT` doit faire partie des supports testés.

## Choix de modélisation

- Chaque client correspond à une séquence chronologique de services.
- Un motif respecte l'ordre, sans exiger que ses éléments soient consécutifs.
- Le support est la proportion de clients dont la séquence contient le motif.
- Pour l'adoption, seule la première utilisation de chaque service est gardée.
- L'historique complet est utilisé par défaut.
- Les identifiants sont pseudonymisés avant l'analyse.
- Les écarts entre groupes sont des associations, pas des relations de cause à effet.

## Dépannage

| Problème | Solution |
|---|---|
| `spmf.jar est introuvable` | vérifier que le fichier est bien `lib/spmf.jar` |
| `java: command not found` | installer Java |
| `ModuleNotFoundError` | activer `.venv` puis réinstaller les dépendances |
| Fichier d'événements introuvable | générer le dataset |
| Limite de temps dépassée | augmenter le support ou la limite |
| `main.py` échoue à la comparaison (motifs absents) | CloSpan n'a pas terminé à ce support : augmenter `COMPARISON_SUPPORT` ou `TIMEOUT_SECONDS` |
