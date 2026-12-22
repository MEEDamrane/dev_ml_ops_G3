# Rapport final - Sprints 5 et 6 (22 decembre 2026)

Environnement de verification : Linux, Python 3.12.3, MLflow 3.19.0, DVC 3.67.1.
**Aucune experience sur BDG2** : `media.githubusercontent.com` etait inaccessible.

## Etat du registre reel

| Element | Valeur |
|---|---|
| Experiences, versions, candidate, champion | aucun |
| Metriques reelles MLflow | aucune |
| Metriques BDG2 existantes (personne 2, `choix-modele.md`, non reproduites ici) | MAE test 5,344 kWh ; gain 15,07 % ; couverture 80,28 % |

## Verifications executees

| Verification | Resultat |
|---|---|
| Tests avant modification | 27/27 |
| Tests apres modification | 44/44 |
| `dvc dag` sur le depot | reussi |
| `dvc repro` sur le depot | echec a `ingest` (resolution DNS) |
| `dvc repro`, copie temporaire synthetique | 7 stages reussis |
| Serveur HTTP : interface, redemarrage | HTTP 200, champion et 26 runs conserves |
| Promotion puis rollback 2 -> 1 (synthetique) | reussis |
| `push` / `pull` sur remote temporaire | reussis |

Pour la promotion synthetique, `coverage_min` a ete abaisse a 0,40 dans la copie temporaire
seulement : avec 0,75, le candidat synthetique etait refuse (couverture test 0,53).
Aucun seuil du depot n'a ete modifie.

## Criteres d'acceptation

| Critere | Etat |
|---|---|
| Serveur, experiences, metriques, artefacts, registre, promotion, rollback | verifies sur synthetique ; a confirmer sur BDG2 |
| DVC initialise, `dvc.yaml`, graphe | verifies |
| Donnees versionnees, `dvc.lock` | a faire avec BDG2 |
| Remote local Windows | script fourni, non execute |
| Reproductibilite | MAE identiques (tolerance 1e-6) sur synthetique |

## Anomalies et points ouverts

- Le travail de la personne 2 n'est pas fusionne dans `main` : cette branche part de
  `feature/machine-learning`, a fusionner d'abord.
- Les scripts PowerShell, Windows et l'image Docker n'ont pas ete executes.
- La couverture de **validation** reelle n'est pas publiee : la promotion peut etre refusee.
- Le Python des experiences precedentes etait 3.12.10 sous Windows.
- Le champion dependra d'un registre local : un registre partage reste a decider.
