import os

from django.contrib.auth.management.commands.createsuperuser import Command as CreerSuperUtilisateur
from django.core.management.base import CommandError

from config.environnement import lire_secret


class Command(CreerSuperUtilisateur):
    help = "Crée le compte admin avec son mot de passe lu depuis un secret Docker."

    def handle(self, *args, **options):
        if options["interactive"]:
            return super().handle(*args, **options)

        mot_de_passe = lire_secret("DJANGO_SUPERUSER_PASSWORD")
        if not mot_de_passe:
            raise CommandError("Le secret DJANGO_SUPERUSER_PASSWORD est absent.")

        # La commande Django attend une variable, seulement le temps de créer le compte.
        ancienne_valeur = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        os.environ["DJANGO_SUPERUSER_PASSWORD"] = mot_de_passe
        try:
            return super().handle(*args, **options)
        finally:
            if ancienne_valeur is None:
                os.environ.pop("DJANGO_SUPERUSER_PASSWORD", None)
            else:
                os.environ["DJANGO_SUPERUSER_PASSWORD"] = ancienne_valeur
