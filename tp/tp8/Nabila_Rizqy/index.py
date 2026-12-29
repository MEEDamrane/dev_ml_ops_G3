"""L'index des documents : découper, calculer les vecteurs une fois, chercher par le sens.

Usage : python -m maintai.rag.index                       (construit l'index de corpus/)
        python -m maintai.rag.index --taille 150 --chevauchement 30
        python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
"""
import argparse
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np

from maintai.config import get_settings

# Un modèle d'embedding, pour le reste du code : des textes en entrée, une matrice en sortie
Embedder = Callable[[list[str]], np.ndarray]


def ollama_embed(textes: list[str]) -> np.ndarray:
    """Un vecteur par texte, calculé par le serveur Ollama (une ligne par texte)."""
    s = get_settings()
    r = httpx.post(f"{s.llm_url}/api/embed", json={"model": s.embed_model, "input": textes}, timeout=600)
    r.raise_for_status()
    return np.array(r.json()["embeddings"], dtype=np.float32)


def normaliser(vecteurs: np.ndarray) -> np.ndarray:
    """Ramène chaque ligne à la longueur 1 : le cosinus devient un simple produit scalaire."""
    return vecteurs / np.linalg.norm(vecteurs, axis=1, keepdims=True)


def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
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


def chercher_mots(question: str, morceaux: list[dict], k: int = 3) -> list[dict]:
    """Recherche lexicale : compte les mots de plus de 3 lettres partagés."""
    question_normalisee = question.lower()
    mots_question = {mot.strip(".,!?;:()") for mot in question_normalisee.split() if len(mot.strip(".,!?;:()")) > 3}

    def score(morceau: dict) -> int:
        mots_morceau = {mot.strip(".,!?;:()") for mot in morceau["texte"].lower().split()}
        return len(mots_question & mots_morceau)

    resultats = sorted(
        ({**morceau, "score": score(morceau)} for morceau in morceaux),
        key=lambda resultat: resultat["score"],
        reverse=True,
    )
    return resultats[:k]


@dataclass
class Index:
    morceaux: list[dict]          # {"source": "procedure_vibration.md", "texte": "..."}
    vecteurs: np.ndarray          # une ligne de longueur 1 par morceau

    def enregistrer(self, dossier: Path) -> None:
        dossier.mkdir(parents=True, exist_ok=True)
        np.save(dossier / "vecteurs.npy", self.vecteurs)
        with (dossier / "morceaux.jsonl").open("w", encoding="utf-8") as f:
            for m in self.morceaux:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")

    @classmethod
    def charger(cls, dossier: Path) -> "Index":
        if not (dossier / "vecteurs.npy").exists():
            raise FileNotFoundError(f"Pas d'index dans {dossier} : lancez python -m maintai.rag.index")
        with (dossier / "morceaux.jsonl").open(encoding="utf-8") as f:
            morceaux = [json.loads(line) for line in f]
        return cls(morceaux, np.load(dossier / "vecteurs.npy"))


def construire_index(
    dossier: Path,
    embed: Embedder,
    taille: int = 60,
    chevauchement: int = 15,
    avec_titre: bool = False,
) -> Index:
    """Découpe chaque document .md du dossier, et calcule le vecteur de chaque morceau."""
    morceaux = []
    for chemin in sorted(dossier.glob("*.md")):
        texte = chemin.read_text(encoding="utf-8")
        lignes = texte.splitlines()
        titre = lignes[0].lstrip("#").strip() if lignes else ""
        for morceau in decouper(texte, taille, chevauchement):
            texte_morceau = f"{titre}\n{morceau}" if avec_titre and titre else morceau
            morceaux.append({"source": chemin.name, "texte": texte_morceau})
    if not morceaux:
        raise FileNotFoundError(f"Aucun document .md dans {dossier}")
    return Index(morceaux, normaliser(embed([m["texte"] for m in morceaux])))


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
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


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m maintai.rag.index")
    p.add_argument("--taille", type=int, default=60, help="mots par morceau")
    p.add_argument("--chevauchement", type=int, default=15, help="mots partagés par deux morceaux voisins")
    p.add_argument("--question", help="chercher dans l'index existant au lieu de le construire")
    p.add_argument("--titre", action="store_true", help="ajouter la première ligne du document au début de chaque morceau")
    p.add_argument("-k", type=int, default=3)
    args = p.parse_args(sys.argv[1:] if argv is None else argv)
    s = get_settings()
    if args.question:
        for r in chercher(args.question, Index.charger(s.index_dir), ollama_embed, args.k):
            print(f"{r['score']:.3f}  {r['source']:<32} {r['texte'][:70]}...")
        return 0
    debut = time.perf_counter()
    index = construire_index(s.corpus_dir, ollama_embed, args.taille, args.chevauchement, args.titre)
    index.enregistrer(s.index_dir)
    print(f"{len(index.morceaux)} morceaux de {args.taille} mots (chevauchement {args.chevauchement}), "
          f"vecteurs de {index.vecteurs.shape[1]} nombres, {time.perf_counter() - debut:.0f} s -> {s.index_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
