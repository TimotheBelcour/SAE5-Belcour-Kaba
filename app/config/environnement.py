import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

DOSSIER_PROJET = Path(__file__).resolve().parents[2]


def lire_secret(nom: str) -> str:
    """Lit une valeur sensible depuis une variable ou un fichier Docker."""
    valeur = os.environ.get(nom, "")
    fichier = os.environ.get(f"{nom}_FILE", "")

    if valeur and fichier:
        raise ImproperlyConfigured(f"Définir {nom} ou {nom}_FILE, pas les deux.")

    if not fichier:
        return valeur

    chemin = Path(fichier)
    if not chemin.is_absolute():
        chemin = DOSSIER_PROJET / chemin

    try:
        # On enlève seulement le retour à la ligne ajouté par l'éditeur.
        valeur = chemin.read_text(encoding="utf-8").rstrip("\r\n")
    except (OSError, UnicodeError):
        raise ImproperlyConfigured(
            f"Impossible de lire le fichier indiqué par {nom}_FILE."
        ) from None

    if not valeur.strip():
        raise ImproperlyConfigured(f"Le fichier indiqué par {nom}_FILE est vide.")

    return valeur
