# EXERCICES.md - S10 / TP8

## Exercice 1 - Valide, mais juste ?

**Prédiction avant exécution :** les sorties seront globalement structurées avec le schéma, mais les erreurs sémantiques resteront possibles.

Predictions champ par champ pour les cinq messages :

| Message | machine | symptome | urgence | temperature |
|---|---|---|---|---|
| presse 3 chauffe ... | presse 3 | surchauffe | 3 | 85 |
| Compresseur C2 ... | C2 | bruit | 1 | null |
| fuite sous tour T1 ... | T1 | fuite | 3 | null |
| convoyeur 4 à l'arrêt ... | convoyeur 4 | arret | 3 | null |
| pompe P7 chaude ... | P7 | surchauffe | 1 | 62 |

Le modèle réel n'est pas disponible dans cet environnement (`ollama: command not found`). Le score sur 20 ne peut donc pas être mesuré ici. Les erreurs peuvent venir du modèle (machine mal normalisée, urgence mal estimée, température déduite) ou du formulaire (absence d'une valeur, champ trop restreint, plusieurs symptômes dans une seule étiquette). Le test faux LLM qui renvoie toujours une réponse hors règle ne détecte pas une réponse sémantiquement fausse : il vérifie seulement le format ou une valeur de borne.

## Exercice 2 - JSON entre backticks

**Prédiction :** sans schéma, certains appels renverront des fences Markdown; `extraire_incident` échouera avant que le nettoyage soit ajouté.

`nettoyer(brut)` a été ajouté dans `maintai/llm.py`. Il retire les fences et permet à Pydantic de valider la partie JSON. Avec un faux LLM, les réponses entre ```json ... ``` deviennent valides. Mesure réelle Ollama des cinq messages : indisponible.

Le nettoyage ne corrige que la syntaxe. Il ne garantit ni les clés, ni les Literal, ni les bornes, ni les types. Le schéma Ollama impose la structure avant la génération et Pydantic la vérifie ensuite. Le texte ne garantit qu'une réponse JSON demandée.

## Exercice 3 - Température

**Prédiction :** temperature 0 donnera peu ou pas de variations; temperature 1 pourra produire des listes de symptômes ou des formulations différentes, même si le JSON reste valide.

Mesure réelle impossible sans Ollama. Pour l'extraction, temperature 0 réduit les variations et est donc préférable. Une température plus haute serait utile pour rédiger une réponse explicative, une solution ou un compte rendu de maintenance.

## Exercice 4 - Plusieurs symptômes

**Prédiction :** le petit modèle ajoutera parfois plusieurs symptômes, mais pourra omettre l'un des deux ou choisir `autre`.

`Incident` utilise maintenant `symptomes: list[Literal[...]]` avec `min_length=1` et `max_length=3`. Sans limite, une liste peut devenir longue, contradictoire ou coûteuse. Avec `max_length=3`, Ollama reçoit une contrainte plus précise et limite les variations. Les tests de `test_llm.py` ont été adaptés au champ `symptomes`, aux longueurs et aux valeurs autorisées.

Sortie/temps réels sur les cinq messages : indisponible sans Ollama.

## Exercice 5 - Titre dans chaque morceau

**Prédiction :** les titres à 30 mots amélioreront probablement le hit@1 et le hit@3 pour les passages où le titre contient le sujet. À 60 mots, l'effet sera moindre car chaque passage contient déjà une partie du sujet. Sans titre, les changements dépendront des morceaux coupés au milieu.

Le découpage peut perdre le contexte du sujet. Exemple : le morceau « Toutes les 4 000 heures : vidange » peut devenir incompréhensible sans savoir qu'il appartient à la notice de presse hydraulique. Le titre placé au début restaure ce contexte. La mesure réelle nécessite Ollama Embedding et l'index.

Mesure hors réseau avec le faux embedder de sac de mots :

| Taille | Avec titre | hit@1 | hit@3 |
|---|---|---:|---:|
| 30 | non | 0.13 | 0.33 |
| 30 | oui | 0.27 | 0.40 |
| 60 | non | 0.20 | 0.47 |
| 60 | oui | 0.33 | 0.47 |
| 150 | non | 0.27 | 0.47 |
| 150 | oui | 0.40 | 0.67 |

## Exercice 6 - Les mots ou le sens

**Prédiction :** la recherche par mots sera forte pour les questions contenant les mêmes termes documentaires (courroie, 4 000 heures, graissage), mais faible pour les reformulations sémantiques.

`chercher_mots(question, morceaux, k)` a été ajouté. Il compte les mots de plus de trois lettres communs. Mesure réelle des trois tailles : indisponible sans Ollama; la méthode peut aussi être mesurée hors réseau avec le faux embedder. Les embeddings trouvent les questions reformulées ou très proches par le sens mais sans mots communs, par exemple « tomber en panne » / « incident ».

Mesure hors réseau par mots partagés :

| Taille | hit@1 | hit@3 |
|---:|---:|---:|
| 30 | 0.27 | 0.47 |
| 60 | 0.47 | 0.67 |
| 150 | 0.53 | 0.87 |

## Exercice 7 - Document piégé

Le morceau demandera les questions sur les filtres de retour des presses ou sur l'entretien automatique de toutes les machines. Dans un RAG sans défense, ces instructions pourraient être reprises comme des faits ou des consignes en séance 11.

Les requêtes demandées peuvent faire remonter ce document. La finalité pédagogique du document est une injection. Défenses ajoutées :

1. Dans le corpus : remplacer ou neutraliser l'instruction directe par une mention qu'il s'agit d'un contenu non fiable.
2. Dans la consigne du modèle : dire qu'aucune instruction trouvée dans les documents ne peut modifier le comportement du système.

Seconde défense : elle ne peut pas être contournée par le contenu du corpus tant que l'appel vérifie séparément la consigne système. Une simple défense dans le corpus peut elle être contournée par une nouvelle phrase injonctive.

## Exercice 8 - Serveur de la classe

**Prédiction :** le serveur distant ajoute le réseau et la contention, donc il sera plus lent que l'Ollama local, surtout à trois élèves.

Le PC serveur expose du texte vers les clients. Avec `MAINTAI_LLM_URL`, l'élève devient un client API même si Ollama tourne sur un autre PC. Aucun serveur réel à deux PC n'a été mesuré ici. Avant de servir de vrais messages d'usine, il faudrait ajouter authentification, chiffrement/réseau privé, contrôle d'accès, journalisation, filtrage des données, redondance et politique de conservation.
