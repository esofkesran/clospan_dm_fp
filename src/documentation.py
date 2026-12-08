"""Text of the documentation tab (shown to the user, hence in French)."""

DOCUMENTATION = """
### Ce que fait l'application
Elle recherche les **motifs séquentiels fermés** dans les parcours clients
d'un opérateur de télécommunication, avec CloSpan (SPMF).

### Entrée
Un CSV avec une ligne par événement : `customer_id`, `timestamp`
(AAAA-MM-JJ HH:MM:SS), `event`, `profile`, `churn` (1 = parti).

### Sorties
Motifs et supports, comparaison fidèles / désabonnés, temps, mémoire,
et export CSV des résultats.

### Choix de modélisation
- Un client correspond à une séquence chronologique de services.
- Un motif respecte l'ordre, mais ses éléments ne sont pas forcément consécutifs.
- Le support est la proportion de clients dont la séquence contient le motif.
- **Adoption** : seule la première utilisation de chaque service est gardée,
  *dans la période observée*.
- La limite aux N derniers événements est désactivée par défaut.
- Les identifiants sont pseudonymisés.

### Précautions de lecture
- Les écarts entre groupes sont des **associations**, pas des causes.
- Le jeu de données fourni avec le projet est **simulé**.
- La limite de temps s'applique à chaque exécution, démarrage de Java compris.
"""
