from pathlib import Path
from secrets import token_urlsafe
from shutil import copyfile

from dotenv import dotenv_values, set_key, unset_key

FICHIERS_SECRETS = {
    "DJANGO_SECRET_KEY": "django_secret_key.txt",
    "POSTGRES_PASSWORD": "postgres_password.txt",
    "DJANGO_SUPERUSER_PASSWORD": "django_superuser_password.txt",
}


def initialiser_secrets(dossier_projet: Path) -> None:
    """Prépare les fichiers sans changer les secrets déjà présents."""
    fichier_env = dossier_projet / ".env"
    if not fichier_env.exists():
        copyfile(dossier_projet / ".env.example", fichier_env)

    variables = dotenv_values(fichier_env)

    for nom, nom_fichier in FICHIERS_SECRETS.items():
        chemin_config = variables.get(f"{nom}_FILE") or f"secrets/{nom_fichier}"
        chemin = Path(chemin_config)
        if not chemin.is_absolute():
            chemin = dossier_projet / chemin

        ancienne_valeur = variables.get(nom)
        if chemin.exists():
            valeur = chemin.read_text(encoding="utf-8").rstrip("\r\n")
            if not valeur.strip():
                raise ValueError(f"Le fichier de {nom} est vide.")
            if ancienne_valeur and ancienne_valeur != valeur:
                raise ValueError(
                    f"Le fichier de {nom} diffère de .env : vérifier avant de continuer."
                )
        else:
            # On garde notamment le mot de passe de la base existante.
            valeur = ancienne_valeur or token_urlsafe(50)
            chemin.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with chemin.open("x", encoding="utf-8", newline="\n") as fichier:
                fichier.write(valeur + "\n")
            # Le conteneur Django doit pouvoir lire le fichier monté par Docker.
            chemin.chmod(0o644)

        set_key(fichier_env, f"{nom}_FILE", str(chemin_config))
        if nom in variables:
            unset_key(fichier_env, nom)


if __name__ == "__main__":
    try:
        initialiser_secrets(Path(__file__).resolve().parents[2])
    except (OSError, ValueError) as erreur:
        raise SystemExit(str(erreur)) from None
    print("Fichier .env et secrets locaux prêts. Aucune valeur sensible affichée.")
