# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :*g3* …  ·  **Membres :*RIZQY NABILA* …  ·  **Date :** 13/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```
Non disponible sur cet environnement : Ollama n'est pas installé
(`ollama: command not found`).
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
Non disponible : la baseline initiale n'a pas été exécutée avant les modifications.
Dans cet environnement, le polycopié annonce 16 échecs dans les tests TP8
et 57 tests réussis avec le CI de départ.
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : prédiction à confirmer avec Ollama — environ 3 réponses valides sur 5.
Avec : prédiction à confirmer avec Ollama — 5 réponses valides sur 5.

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as erreur:
            if essai == 0:
                consigne = consigne + "\n\nRéponse invalide : " + erreur.errors()[0]["msg"]
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
Non disponible : Ollama n'est pas installé dans cet environnement.
À exécuter sur un poste équipé avec :
python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

La sortie peut être structurellement valide mais contenir une mauvaise
machine, un mauvais symptôme, une urgence mal estimée ou une température
déduite même si elle n'est pas présente dans le message. Pydantic vérifie les
types et les bornes, mais pas la fidélité au contenu source.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Je prévois que les morceaux de 30 mots auront les meilleurs hit@3 et hit@1 :
leurs passages sont plus ciblés et devraient faire apparaître précisément les
réponses attendues dans le premier résultat. Les morceaux de 150 mots risquent
d'être plus généraux, avec plusieurs sujets concurrents dans le même vecteur.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    if not mots:
        return []
    if len(mots) <= taille:
        return [" ".join(mots)]

    pas = taille - chevauchement
    morceaux = []
    debut = 0
    while debut < len(mots):
        morceau = mots[debut:debut + taille]
        if morceau:
            morceaux.append(" ".join(morceau))
        if debut + taille >= len(mots):
            break
        debut += pas
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    vecteur_question = normaliser(embed([question]))[0]
    scores = index.vecteurs @ vecteur_question
    meilleurs = np.argsort(scores)[-k:][::-1]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in meilleurs
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
Non disponible : Ollama n'est pas installé dans cet environnement.
Sorties à coller après avoir construit chaque index avec les deux tailles.
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | À mesurer | À mesurer | À mesurer | À mesurer |
| 150, 30 | À mesurer | À mesurer | À mesurer | À mesurer |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

À documenter après une exécution réelle : préciser la question, le résultat
erroné, sa source et son score, puis expliquer pourquoi son contenu peut avoir
mieux ressemblé à la question que le passage attendu.

## 4. Décision : l'ADR 007 « taille des morceaux »

L'ADR devra reprendre les mesures réelles de hit@1, hit@3, du nombre de
morceaux et du temps d'indexation avant que la taille finale ne soit décidée.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?

Le LLM est injecté afin que la logique puisse être testée avec une fonction déterministe. Dans la CI, aucun Ollama ni appel réseau ne serait fiable ; les tests utilisent donc un faux LLM et vérifient uniquement le comportement de la fonction.

2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?

Non. Le test prouve seulement que une première réponse invalide est suivie d'un second appel contenant l'erreur Pydantic. Il ne garantit pas que le vrai modèle comprenne cette information et produise une meilleure réponse.

3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?

Les embeddings doivent vivre dans le même espace vectoriel. Un modèle produit des coordonnées selon sa propre représentation ; utiliser deux modèles rendrait les comparaisons par cosinus ininterprétables.

4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?

À analyser relativement aux autres scores de la même recherche. 0,40 est supérieur à de nombreux passages sans rapport, mais la métrique `hit@k` vérifie aussi que la bonne source contient la réponse attendue.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

À compléter après les opérations Git. Implémentation locale effectuée sur la branche du workspace :
les 10 tests `test_llm.py` et les 13 tests `test_rag.py` passent ensemble
(23 tests réussis). La suite globale n'a pas pu être lancée complètement dans
cet environnement à cause d'une incompatibilité NumPy/Pandas locale.

Reste à confirmer :

- installation et disponibilité des modèles Ollama ;
- prédictions sur les cinq messages réels ;
- temps de réponse du LLM ;
- index réel et mesure hit@1/hit@3 pour 30 et 150 mots ;
- relecture, PR verte, fusion et tag `tp8`.

## 7. Ce qui reste flou

…
