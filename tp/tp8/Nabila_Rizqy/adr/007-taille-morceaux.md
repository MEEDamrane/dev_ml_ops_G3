# ADR 007 : taille des morceaux RAG

## Statut

Provisoire - mesure réelle Ollama requise.

## Contexte

Le découpage de 60 mots par défaut utilise 15 mots de chevauchement. Les exercices comparent 30 et 60 mots, puis les variantes avec titre. Une mesure hors réseau avec le faux embedder de sac de mots donne :

| Taille | Avec titre | hit@1 | hit@3 |
|---|---|---:|---:|
| 30 | non | 0.13 | 0.33 |
| 30 | oui | 0.27 | 0.40 |
| 60 | non | 0.20 | 0.47 |
| 60 | oui | 0.33 | 0.47 |

## Décision provisoire

Conserver 60 mots avec titre pour la suite du TP tant que les mesures réelles des embeddings ne contredisent pas ces résultats. Les morceaux à 30 mots sont plus nombreux et plus coûteux à indexer ; les mesures avec titre suggèrent que 60 mots donnent plus de contexte sans perdre autant de précision.

## Conséquences

La construction doit accepter l'option `--titre`. La taille finale doit être confirmée avec les embeddings Ollama sur les 15 questions, avec et sans titre, puis comparée aux temps d'indexation et au nombre de morceaux.
